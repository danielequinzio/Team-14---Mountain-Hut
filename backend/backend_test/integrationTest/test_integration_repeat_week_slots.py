"""
Integration tests of the week copy endpoint (POST /slots/week/copy).

The route runs against the real test db created by conftest.py and the real
authentication (the as_warden override is removed: the user logs in for real).
Each test inserts only the rows it needs. Run from the backend folder with:

      python -m pytest backend_test -v
"""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlmodel import select

from app.main import app
from app.models import Booking, Roles, Slot, SlotTable, Table, User
from app.services.auth import hash_password
from app.services.slot import slot_start

HUT_TZ = ZoneInfo("Europe/Rome")
URL = "/slots"
PASSWORD = "password123"
DAY = date(2030, 1, 10)


# ---------- Helpers ----------

def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), HUT_TZ)


def add_user(session, username: str, role: Roles) -> User:
    name, surname = username.split(".")
    user = User(username=username, name=name.title(), surname=surname.title(),
                email=f"{username}@mail.example", mobile_number="+39 333 000 0000",
                password_hash=hash_password(PASSWORD), role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def login(client, user: User):
    """Real login: the client keeps the session cookie for the next requests."""
    response = client.post("/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200
    return client


def add_table(session, number: int, capacity: int = 4) -> int:
    table = Table(number=number, capacity=capacity, location="Main hall")
    session.add(table)
    session.commit()
    return table.id


def slot_tables(session, slot_id: int) -> dict[int, int]:
    """table_id -> occupied seats of a slot, as stored in the db."""
    session.expire_all()    # read what the api committed
    rows = session.exec(
        select(SlotTable.table_id, SlotTable.occupied_seats).where(SlotTable.slot_id == slot_id)
    ).all()
    return dict(rows)


# ---------- Fixtures ----------

@pytest.fixture(autouse=True)
def real_auth(as_warden):
    """Removes the as_warden override of conftest.py: the real token and role checks run."""
    app.dependency_overrides.clear()


@pytest.fixture
def warden(session) -> User:
    return add_user(session, "luca.bonetti", Roles.WARDEN)


@pytest.fixture
def as_warden_client(client, warden):
    return login(client, warden)


@pytest.fixture
def add_slot(session, warden):
    """Factory: adds a slot with the given tables, optionally with seats already occupied."""
    def _add_slot(start: datetime, table_ids=(), occupied: dict[int, int] | None = None) -> int:
        occupied = occupied or {}
        slot = Slot(start_time=start, end_time=start + timedelta(minutes=90), created_by=warden.id)
        session.add(slot)
        session.flush()
        session.add_all([
            SlotTable(slot_id=slot.id, table_id=t, occupied_seats=occupied.get(t, 0)) for t in table_ids
        ])
        session.commit()
        return slot.id

    return _add_slot


# ---------- Tests: authentication ----------

def test_anonymous_user_is_rejected(client):
    assert client.post(f"{URL}/week/copy").status_code == 401


# ---------- Tests: POST /slots/week/copy ----------

WEEK_URL = f"{URL}/week/copy"
MONDAY = date(2030, 1, 7)               # DAY (thursday Jan 10) is in the week Jan 7 - Jan 13
NEXT_WEEK = DAY + timedelta(weeks=1)    # thursday Jan 17, week Jan 14 - Jan 20


def week_payload(source: date = DAY, target: date = NEXT_WEEK, weeks: int = 1) -> dict:
    return {"source_week": source.isoformat(), "target_week": target.isoformat(), "number_of_weeks": weeks}


def stored_starts(session) -> list[datetime]:
    """Start of every slot in the db, in hut time and in order."""
    session.expire_all()    # read what the api committed
    return sorted(slot_start(slot) for slot in session.exec(select(Slot)).all())


def test_copy_week(as_warden_client, session, add_slot, warden):
    t1, t2 = add_table(session, 1), add_table(session, 2)
    lunch = add_slot(at(DAY, 12), [t1, t2], occupied={t1: 3})
    dinner = add_slot(at(DAY + timedelta(days=1), 19))    # no tables

    response = as_warden_client.post(WEEK_URL, json=week_payload())

    assert response.status_code == 201
    copies = response.json()
    assert [c["created_by"] for c in copies] == [warden.id, warden.id]
    assert stored_starts(session) == [
        at(DAY, 12), at(DAY + timedelta(days=1), 19),
        at(NEXT_WEEK, 12), at(NEXT_WEEK + timedelta(days=1), 19),
    ]
    # the tables are copied without the bookings, and the source week is unchanged
    assert slot_tables(session, copies[0]["id"]) == {t1: 0, t2: 0}
    assert slot_tables(session, copies[1]["id"]) == {}
    assert slot_tables(session, lunch) == {t1: 3, t2: 0}
    assert session.get(Slot, dinner) is not None


def test_copy_week_over_several_weeks(as_warden_client, session, add_slot):
    add_slot(at(DAY, 12))

    response = as_warden_client.post(WEEK_URL, json=week_payload(weeks=3))

    assert response.status_code == 201
    assert len(response.json()) == 3
    assert stored_starts(session) == [at(DAY + timedelta(weeks=i), 12) for i in range(4)]


def test_copy_week_replaces_target_without_bookings(as_warden_client, session, add_slot):
    t1, t2 = add_table(session, 1), add_table(session, 2)
    add_slot(at(DAY, 12), [t1])
    add_slot(at(NEXT_WEEK, 12), [t2])    # same time as the copy: replaced, not an overlap

    response = as_warden_client.post(WEEK_URL, json=week_payload())

    assert response.status_code == 201
    new = response.json()[0]["id"]
    assert stored_starts(session) == [at(DAY, 12), at(NEXT_WEEK, 12)]
    # the old slot and its table t2 are gone (sqlite may give the new slot the same id)
    assert slot_tables(session, new) == {t1: 0}
    assert session.exec(select(SlotTable).where(SlotTable.table_id == t2)).all() == []


def test_copy_week_target_with_bookings(as_warden_client, session, add_slot, warden):
    t1 = add_table(session, 1)
    add_slot(at(DAY, 12))
    booked = add_slot(at(NEXT_WEEK, 19), [t1], occupied={t1: 2})
    session.add(Booking(user_id=warden.id, slot_id=booked, party_size=2))
    session.commit()

    response = as_warden_client.post(WEEK_URL, json=week_payload())

    assert response.status_code == 409
    assert response.json() == {"detail": "A target week contains bookings and cannot be replaced"}
    assert stored_starts(session) == [at(DAY, 12), at(NEXT_WEEK, 19)]    # nothing replaced
    assert slot_tables(session, booked) == {t1: 2}


def test_copy_week_overlapping_slot(as_warden_client, session, add_slot, warden):
    add_slot(at(MONDAY, 12))    # copied to monday Jan 21 12:00-13:30
    target = MONDAY + timedelta(weeks=2)
    # from sunday Jan 20 22:00 to monday Jan 21 13:00: it starts before the target week
    session.add(Slot(start_time=at(target - timedelta(days=1), 22), end_time=at(target, 13),
                     created_by=warden.id))
    session.commit()

    response = as_warden_client.post(WEEK_URL, json=week_payload(source=MONDAY, target=target))

    assert response.status_code == 409
    assert response.json() == {"detail": "The copied schedule overlaps an existing slot"}
    assert len(stored_starts(session)) == 2    # no copy created


def test_copy_week_empty_source(as_warden_client, session, add_slot):
    add_slot(at(NEXT_WEEK, 12))    # only in the target week

    response = as_warden_client.post(WEEK_URL, json=week_payload())

    assert response.status_code == 400
    assert response.json() == {"detail": "The source week has no slots"}
    assert stored_starts(session) == [at(NEXT_WEEK, 12)]


@pytest.mark.parametrize("target", [DAY, DAY - timedelta(weeks=1)], ids=["same-week", "earlier-week"])
def test_copy_week_target_not_after_source(as_warden_client, add_slot, target):
    add_slot(at(DAY, 12))

    response = as_warden_client.post(WEEK_URL, json=week_payload(target=target))

    assert response.status_code == 400
    assert response.json() == {"detail": "The target week must be after the source week"}


def test_copy_week_target_not_in_future(as_warden_client, add_slot):
    today = datetime.now(HUT_TZ).date()
    add_slot(at(today - timedelta(weeks=1), 12))

    response = as_warden_client.post(WEEK_URL, json=week_payload(source=today - timedelta(weeks=1),
                                                                  target=today))

    assert response.status_code == 400
    assert response.json() == {"detail": "The target week must be in the future"}


@pytest.mark.parametrize("field, value", [
    ("number_of_weeks", 0),
    ("number_of_weeks", -1),
])
def test_copy_week_invalid_field(as_warden_client, field, value):
    payload = week_payload()
    payload[field] = value

    assert as_warden_client.post(WEEK_URL, json=payload).status_code == 422


@pytest.mark.parametrize("missing", ["source_week", "target_week", "number_of_weeks"])
def test_copy_week_missing_field(as_warden_client, missing):
    payload = week_payload()
    del payload[missing]

    assert as_warden_client.post(WEEK_URL, json=payload).status_code == 422