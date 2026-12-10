"""
Integration tests of the routes used to register a hike (MH-20 - Register a hike)
and its party (MH-23 - Register party members):

POST /hike                  a hike typed in by the hiker, with its party
GET  /hike/popular          the popular (suggested) hikes the hiker can pick
POST /hike/popular/copy     the hiker registers one of the popular hikes with their own times and party
GET  /hike/mine             the hikes registered by the logged-in hiker, with their party
GET  /hike/active           the hikes in progress, with their party, for the staff
PUT  /hike/{id}/party       the hiker changes the party until the hike starts
GET  /point                 the points of interest the hiker can pick as passage points
POST /point/custom          a passage point of the hiker's own

"""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app.main import app
from app.models import Hike, HikePoint, PartyMember, Point, Roles, User
from app.models.hike import HUT_TIMEZONE
from app.services.auth import hash_password

URL = "/hike"
POPULAR_URL = "/hike/popular"
COPY_URL = "/hike/popular/copy"
MINE_URL = "/hike/mine"
ACTIVE_URL = "/hike/active"
PARTY_URL = "/hike/{hike_id}/party"
POINT_URL = "/point"
CUSTOM_POINT_URL = "/point/custom"
PASSWORD = "password123"

# a day far enough in the future that every planned hike is still "before departure"
DAY = (datetime.now(HUT_TIMEZONE) + timedelta(days=30)).date()

# partial details: the hiker may know only some of the people in the party, the phone is optional
PARTY = [
    {"name": "Marco", "surname": "Verdi", "phone_number": "+39 333 111 2222"},
    {"name": "Sara", "surname": "Neri", "phone_number": None},
]


# ---------- Helpers ----------

def add_user(session, username: str, role: Roles = Roles.HIKER, must_change_password=False) -> User:
    name, surname = username.split(".")
    user = User(username=username, name=name.title(), surname=surname.title(),
                email=f"{username}@mail.example", mobile_number="+39 333 000 0000",
                password_hash=hash_password(PASSWORD), role=role,
                must_change_password=must_change_password)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def login(client, user: User):
    """Real login: the client keeps the session cookie for the next requests."""
    response = client.post("/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200
    return client


def add_point(session, name: str, predefined: bool = True) -> Point:
    point = Point(name=name, predefined=predefined)
    session.add(point)
    session.commit()
    session.refresh(point)
    return point


def add_hike(session, hiker: User, start_hour: int, end_hour: int, arrived=False) -> Hike:
    """A hike already registered, written straight into the db."""
    hike = Hike(hiker_id=hiker.id, name="Existing", destination_name="Somewhere",
                start_time=at(start_hour), expected_arrival=at(end_hour), arrived=arrived)
    session.add(hike)
    session.commit()
    session.refresh(hike)
    return hike


def at(hour: int, minute: int = 0, day_offset: int = 0) -> datetime:
    """A time of DAY in the hut's local time."""
    return datetime(DAY.year, DAY.month, DAY.day, hour, minute, tzinfo=HUT_TIMEZONE) + timedelta(days=day_offset)


def iso(value: datetime) -> str:
    """How the frontend sends a time: local time, no offset."""
    return value.replace(tzinfo=None).isoformat()


def same_time(text: str, expected: datetime) -> bool:
    """Compares a time sent back by the api, with or without offset, to the expected one."""
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.tzinfo is None:  # a time without offset is the hut's local time
        value = value.replace(tzinfo=HUT_TIMEZONE)
    return value == expected


def hike_payload(start=None, end=None, **fields) -> dict:
    payload = {
        "name": "Lago Chiaretto",
        "destination_name": "Rifugio Quintino Sella",
        "description": "via the Chiaretto lake",
        "start_time": iso(start or at(8)),
        "expected_arrival": iso(end or at(16)),
        "point_ids": [],
    }
    payload.update(fields)
    return payload


def copy_payload(hike_id: int, start=None, end=None, **fields) -> dict:
    payload = {"hike_id": hike_id, "start_time": iso(start or at(8)), "expected_arrival": iso(end or at(16))}
    payload.update(fields)
    return payload


def party_url(hike_id: int) -> str:
    return PARTY_URL.format(hike_id=hike_id)


def member_fields(member: dict) -> dict:
    """A party member without its id, to compare it with what was sent."""
    return {key: member[key] for key in ("name", "surname", "phone_number")}


def stored_hikes(session, suggested: bool = False) -> list[Hike]:
    session.expire_all()  # read what the api committed
    return session.exec(select(Hike).where(Hike.suggested == suggested).order_by(Hike.id)).all()


def stored_point_ids(session, hike_id: int) -> list[int]:
    session.expire_all()
    return list(session.exec(
        select(HikePoint.point_id).where(HikePoint.hike_id == hike_id).order_by(HikePoint.id)
    ).all())


def stored_members(session, hike_id: int) -> list[PartyMember]:
    session.expire_all()
    return list(session.exec(
        select(PartyMember).where(PartyMember.hike_id == hike_id).order_by(PartyMember.id)
    ).all())


# ---------- Fixtures ----------

@pytest.fixture(autouse=True)
def real_auth(as_warden):
    """Removes the as_warden override of conftest.py: the real token and role checks run."""
    app.dependency_overrides.clear()


@pytest.fixture
def hiker(session):
    return add_user(session, "anna.rossi")


@pytest.fixture
def hiker_client(client, hiker):
    return login(client, hiker)


@pytest.fixture
def popular_hike(session):
    """A popular hike made by the staff through the api, as in the real flow."""
    staff_client = login(TestClient(app), add_user(session, "luca.bonetti", Roles.WARDEN))
    first = add_point(session, "Pian del Re")
    second = add_point(session, "Viso Mozzo")
    response = staff_client.post(POPULAR_URL, json={
        "name": "Giro del Viso", "destination_name": "Rifugio Quintino Sella",
        "description": "via the Chiaretto lake", "duration_minutes": 300,
        "point_ids": [second.id, first.id],
    })
    assert response.status_code == 201
    return response.json()


# ---------- Tests: authentication and roles ----------

@pytest.mark.parametrize("method, url", [
    ("post", URL),
    ("get", MINE_URL),
    ("get", ACTIVE_URL),
    ("get", POPULAR_URL),
    ("post", COPY_URL),
    ("put", party_url(1)),
    ("get", POINT_URL),
    ("post", CUSTOM_POINT_URL),
])
def test_anonymous_user_is_rejected(client, method, url):
    assert getattr(client, method)(url).status_code == 401


@pytest.mark.parametrize("method, url, body", [
    ("post", URL, hike_payload()),
    ("post", COPY_URL, copy_payload(1)),
    ("get", MINE_URL, None),
    ("put", party_url(1), {"party_size": 2}),
    ("post", CUSTOM_POINT_URL, {"name": "My bivouac"}),
])
def test_staff_cannot_register_hikes(client, session, method, url, body):
    # warden and employee go through the same role check: one staff role is enough
    login(client, add_user(session, "giulia.ferrero", Roles.EMPLOYEE))

    response = client.request(method.upper(), url, json=body)

    assert response.status_code == 403
    assert response.json() == {"detail": "Not enough permissions"}
    assert stored_hikes(session) == []


def test_hiker_cannot_view_active_hikes(hiker_client):
    assert hiker_client.get(ACTIVE_URL).status_code == 403


# ---------- Tests: POST /hike ----------

def test_register_hike_with_route_and_passage_points(hiker_client, session, hiker):
    lake = add_point(session, "Lago Chiaretto")
    viso = add_point(session, "Viso Mozzo")

    response = hiker_client.post(URL, json=hike_payload(point_ids=[viso.id, lake.id]))

    assert response.status_code == 201
    body = response.json()
    assert body["hiker_id"] == hiker.id
    assert body["name"] == "Lago Chiaretto"
    assert body["destination_name"] == "Rifugio Quintino Sella"
    assert body["description"] == "via the Chiaretto lake"
    assert same_time(body["start_time"], at(8))
    assert same_time(body["expected_arrival"], at(16))
    assert body["arrived"] is False
    assert body["suggested"] is False
    assert [point["name"] for point in body["points"]] == ["Viso Mozzo", "Lago Chiaretto"]
    assert (body["party_size"], body["party_members"]) == (None, [])  # no info about the party (MH-20)
    [stored] = stored_hikes(session)
    assert stored.id == body["id"]
    assert stored.hiker_id == hiker.id
    assert stored_point_ids(session, stored.id) == [viso.id, lake.id]  # order kept in the db


def test_register_hike_with_a_custom_passage_point(hiker_client, session):
    custom = hiker_client.post(CUSTOM_POINT_URL, json={"name": "  Bivacco Berardo "})
    assert custom.status_code == 201
    assert custom.json()["name"] == "Bivacco Berardo"
    assert custom.json()["predefined"] is False

    response = hiker_client.post(URL, json=hike_payload(point_ids=[custom.json()["id"]]))

    assert response.status_code == 201
    assert response.json()["points"] == [custom.json()]


def test_register_hike_blank_route_is_saved_as_none(hiker_client, session):
    response = hiker_client.post(URL, json=hike_payload(description="   "))

    assert response.status_code == 201
    assert response.json()["description"] is None
    [stored] = stored_hikes(session)
    assert stored.description is None


def test_register_hike_unknown_point_saves_nothing(hiker_client, session):
    lake = add_point(session, "Lago Chiaretto")

    response = hiker_client.post(URL, json=hike_payload(point_ids=[lake.id, 999]))

    assert response.status_code == 404
    assert response.json() == {"detail": "Points not found: [999]"}
    assert stored_hikes(session) == []


@pytest.mark.parametrize("missing", ["name", "destination_name", "start_time", "expected_arrival"])
def test_register_hike_missing_field(hiker_client, session, missing):
    payload = hike_payload()
    del payload[missing]

    assert hiker_client.post(URL, json=payload).status_code == 422
    assert stored_hikes(session) == []


@pytest.mark.parametrize("fields", [
    {"expected_arrival": iso(at(8))},  # return not after departure
    {"point_ids": [1, 1]},  # same point twice
    {"party_size": 1, "party_members": PARTY},  # more members than people in the party
], ids=["return_not_after_departure", "duplicate_points", "more_members_than_party_size"])
def test_register_hike_invalid_data(hiker_client, session, fields):
    add_point(session, "Lago Chiaretto")

    assert hiker_client.post(URL, json=hike_payload(**fields)).status_code == 422
    assert stored_hikes(session) == []


# ---------- Tests: POST /hike, departure and overlapping hikes ----------

def test_register_hike_after_departure_is_rejected(hiker_client, session):
    start = datetime.now(HUT_TIMEZONE) - timedelta(hours=1)

    response = hiker_client.post(URL, json=hike_payload(start=start, end=start + timedelta(hours=5)))

    assert response.status_code == 422
    assert response.json() == {"detail": "The hike must be registered before its departure"}
    assert stored_hikes(session) == []


@pytest.mark.parametrize("start, end", [
    (at(6), at(9)),  # ends during the existing one
    (at(15), at(18)),  # starts during the existing one
    (at(10), at(12)),  # inside the existing one
    (at(6), at(18)),  # contains the existing one
], ids=["ends_inside", "starts_inside", "inside", "contains"])
def test_register_overlapping_hike_is_rejected(hiker_client, session, hiker, start, end):
    existing = add_hike(session, hiker, 8, 16)

    response = hiker_client.post(URL, json=hike_payload(start=start, end=end))

    assert response.status_code == 409
    assert response.json() == {"detail": "The hike overlaps with another hike of yours"}
    assert [hike.id for hike in stored_hikes(session)] == [existing.id]  # the latest is rejected


def test_register_overlapping_hike_sent_in_another_timezone(hiker_client, session, hiker):
    add_hike(session, hiker, 8, 16)
    # 10:00-12:00 hut time, sent in UTC with an explicit offset
    start = at(10).astimezone(timezone.utc).isoformat()
    end = at(12).astimezone(timezone.utc).isoformat()

    response = hiker_client.post(URL, json={**hike_payload(), "start_time": start, "expected_arrival": end})

    assert response.status_code == 409
    assert len(stored_hikes(session)) == 1


@pytest.mark.parametrize("start, end", [
    (at(16), at(19)),  # starts when the existing one ends
    (at(5), at(8)),  # ends when the existing one starts
    (at(8, day_offset=1), at(16, day_offset=1)),  # the next day
], ids=["right_after", "right_before", "next_day"])
def test_register_non_overlapping_hike(hiker_client, session, hiker, start, end):
    add_hike(session, hiker, 8, 16)

    response = hiker_client.post(URL, json=hike_payload(start=start, end=end))

    assert response.status_code == 201
    assert len(stored_hikes(session)) == 2


def test_overlap_ignores_other_hikers_and_ended_hikes(hiker_client, session, hiker):
    add_hike(session, add_user(session, "paolo.bianchi"), 8, 16)  # another hiker
    add_hike(session, hiker, 8, 16, arrived=True)  # already back

    response = hiker_client.post(URL, json=hike_payload())

    assert response.status_code == 201
    assert len(stored_hikes(session)) == 3


# ---------- Tests: POST /hike, party ----------

def test_register_hike_with_partial_party(hiker_client, session):
    # the hiker knows only 2 of the 4 people: partial details, the phone is optional
    response = hiker_client.post(URL, json=hike_payload(party_size=4, party_members=PARTY))

    assert response.status_code == 201
    body = response.json()
    assert body["party_size"] == 4
    assert [member_fields(m) for m in body["party_members"]] == PARTY
    [stored] = stored_hikes(session)
    assert stored.party_size == 4
    assert [member_fields(m.model_dump()) for m in stored_members(session, stored.id)] == PARTY


# ---------- Tests: GET /hike/mine ----------

def test_my_hikes_empty(hiker_client):
    response = hiker_client.get(MINE_URL)

    assert response.status_code == 200
    assert response.json() == []


def test_my_hikes_only_mine_newest_first_with_points_and_party(hiker_client, session, hiker):
    lake = add_point(session, "Lago Chiaretto")
    viso = add_point(session, "Viso Mozzo")
    other = add_hike(session, add_user(session, "paolo.bianchi"), 8, 16)  # not mine
    session.add(PartyMember(hike_id=other.id, name="Luca", surname="Bianchi"))
    session.commit()
    first = hiker_client.post(URL, json=hike_payload(point_ids=[lake.id])).json()
    second = hiker_client.post(URL, json=hike_payload(
        start=at(8, day_offset=2), end=at(16, day_offset=2), point_ids=[viso.id, lake.id],
        party_size=4, party_members=PARTY)).json()

    response = hiker_client.get(MINE_URL)

    assert response.status_code == 200
    body = response.json()
    assert [hike["id"] for hike in body] == [second["id"], first["id"]]
    assert [[p["id"] for p in hike["points"]] for hike in body] == [[viso.id, lake.id], [lake.id]]
    # each hike only has its own party, in the order sent; a hike without party gives None and []
    assert [hike["party_size"] for hike in body] == [4, None]
    assert [[member_fields(m) for m in hike["party_members"]] for hike in body] == [PARTY, []]
    assert body[0]["party_members"] == second["party_members"]  # same ids as when registered


# ---------- Tests: GET /hike/active ----------

def test_active_hikes_lists_started_unreturned_hikes_for_staff(client, session):
    hiker = add_user(session, "anna.rossi")
    point = add_point(session, "Viso Mozzo", predefined=False)
    now = datetime.now(HUT_TIMEZONE)
    active = Hike(
        hiker_id=hiker.id,
        name="Giro del lago",
        destination_name="Rifugio",
        description="via the lake",
        start_time=now - timedelta(hours=4),
        expected_arrival=now - timedelta(hours=1),
        party_size=3,
    )
    future = Hike(
        hiker_id=hiker.id,
        name="Future hike",
        destination_name="Colle",
        start_time=now + timedelta(hours=1),
        expected_arrival=now + timedelta(hours=4),
    )
    arrived = Hike(
        hiker_id=hiker.id,
        name="Returned hike",
        destination_name="Valley",
        start_time=now - timedelta(hours=5),
        expected_arrival=now - timedelta(hours=2),
        arrived=True,
    )
    suggested = Hike(
        name="Suggested hike",
        destination_name="Peak",
        suggested=True,
        duration_minutes=120,
    )
    session.add_all([active, future, arrived, suggested])
    session.commit()
    session.refresh(active)
    session.add(HikePoint(hike_id=active.id, point_id=point.id))
    session.add_all([PartyMember(hike_id=active.id, **member) for member in PARTY])
    session.commit()
    staff_client = login(client, add_user(session, "luca.bonetti", Roles.EMPLOYEE))

    response = staff_client.get(ACTIVE_URL)

    assert response.status_code == 200
    [body] = response.json()
    assert body["id"] == active.id
    assert body["hiker_username"] == "anna.rossi"
    assert (body["hiker_name"], body["hiker_surname"]) == ("Anna", "Rossi")
    assert body["destination_name"] == "Rifugio"
    assert body["description"] == "via the lake"
    assert body["expected_arrival"] is not None
    assert [item["name"] for item in body["points"]] == ["Viso Mozzo"]
    # the hut staff sees who is taking part in the hike
    assert body["party_size"] == 3
    assert [member_fields(m) for m in body["party_members"]] == PARTY


# ---------- Tests: GET /hike/popular ----------

def test_popular_hikes_empty(hiker_client):
    response = hiker_client.get(POPULAR_URL)

    assert response.status_code == 200
    assert response.json() == []


def test_popular_hikes_shortest_first_without_hikers_hikes(hiker_client, session, hiker, popular_hike):
    session.add(Hike(name="Alba", destination_name="Colle", duration_minutes=120, suggested=True))
    session.commit()
    add_hike(session, hiker, 8, 16)  # a hiker's hike is never listed as popular

    response = hiker_client.get(POPULAR_URL)

    assert response.status_code == 200
    body = response.json()
    assert [hike["name"] for hike in body] == ["Alba", "Giro del Viso"]
    assert body[0]["points"] == []
    assert body[1] == popular_hike  # same route, points and order as when it was created


# ---------- Tests: POST /hike/popular/copy ----------

def test_register_popular_hike(hiker_client, session, hiker, popular_hike):
    response = hiker_client.post(COPY_URL, json=copy_payload(popular_hike["id"], party_size=3,
                                                             party_members=PARTY))

    assert response.status_code == 201
    body = response.json()
    assert body["hiker_id"] == hiker.id
    assert body["suggested"] is False
    assert body["arrived"] is False
    assert (body["name"], body["destination_name"], body["description"]) == (
        popular_hike["name"], popular_hike["destination_name"], popular_hike["description"])
    assert body["points"] == popular_hike["points"]
    assert same_time(body["start_time"], at(8))
    assert same_time(body["expected_arrival"], at(16))
    assert body["party_size"] == 3
    assert [member_fields(m) for m in body["party_members"]] == PARTY
    assert stored_point_ids(session, body["id"]) == [point["id"] for point in popular_hike["points"]]
    assert len(stored_members(session, body["id"])) == 2
    # the popular hike stays as it was: still a template with no hiker
    [template] = stored_hikes(session, suggested=True)
    assert template.hiker_id is None
    assert [hike["id"] for hike in hiker_client.get(MINE_URL).json()] == [body["id"]]


def test_register_popular_hike_with_a_hikers_hike_id(hiker_client, session, hiker):
    # only a suggested hike can be copied, not a hike registered by a hiker
    own = add_hike(session, hiker, 8, 16)

    response = hiker_client.post(COPY_URL, json=copy_payload(own.id, at(8, day_offset=1), at(16, day_offset=1)))

    assert response.status_code == 404
    assert response.json() == {"detail": "Popular hike not found"}
    assert len(stored_hikes(session)) == 1


def test_register_popular_hike_overlapping_is_rejected(hiker_client, session, hiker, popular_hike):
    add_hike(session, hiker, 8, 16)

    response = hiker_client.post(COPY_URL, json=copy_payload(popular_hike["id"], at(12), at(18)))

    assert response.status_code == 409
    assert response.json() == {"detail": "The hike overlaps with another hike of yours"}
    assert len(stored_hikes(session)) == 1  # the copy goes through the same checks as POST /hike


# ---------- Tests: PUT /hike/{id}/party ----------

def test_update_party_replaces_size_and_members(hiker_client, session):
    hike = hiker_client.post(URL, json=hike_payload(party_size=2, party_members=PARTY[:1])).json()
    new_party = [PARTY[1], {"name": "Luca", "surname": "Bianchi", "phone_number": "+39 333 555 6666"}]

    response = hiker_client.put(party_url(hike["id"]), json={"party_size": 3, "party_members": new_party})

    assert response.status_code == 200
    body = response.json()
    assert body["party_size"] == 3
    assert [member_fields(m) for m in body["party_members"]] == new_party
    assert [member_fields(m.model_dump()) for m in stored_members(session, hike["id"])] == new_party
    [mine] = hiker_client.get(MINE_URL).json()  # the GET shows the updated party
    assert (mine["party_size"], mine["party_members"]) == (3, body["party_members"])


def test_update_party_with_no_info_clears_the_party(hiker_client, session):
    hike = hiker_client.post(URL, json=hike_payload(party_size=4, party_members=PARTY)).json()

    response = hiker_client.put(party_url(hike["id"]), json={})

    assert response.status_code == 200
    assert (response.json()["party_size"], response.json()["party_members"]) == (None, [])
    assert stored_members(session, hike["id"]) == []


def test_update_party_after_departure_is_rejected(hiker_client, session, hiker):
    now = datetime.now(HUT_TIMEZONE)
    started = Hike(hiker_id=hiker.id, name="Started", destination_name="Somewhere", party_size=2,
                   start_time=now - timedelta(hours=1), expected_arrival=now + timedelta(hours=3))
    session.add(started)
    session.commit()
    session.refresh(started)

    response = hiker_client.put(party_url(started.id), json={"party_size": 3})

    assert response.status_code == 409
    assert response.json() == {"detail": "The party can only be changed before the hike starts"}
    assert stored_hikes(session)[0].party_size == 2


def test_update_party_of_another_hikers_hike_is_not_found(hiker_client, session):
    other = add_hike(session, add_user(session, "paolo.bianchi"), 8, 16)

    response = hiker_client.put(party_url(other.id), json={"party_size": 3})

    assert response.status_code == 404
    assert response.json() == {"detail": "Hike not found"}
    assert stored_hikes(session)[0].party_size is None


# ---------- Tests: points the hiker can pick ----------

def test_points_only_points_of_interest_by_name(hiker_client, session):
    add_point(session, "viso Mozzo")
    add_point(session, "Lago Chiaretto")
    add_point(session, "Bivacco mio", predefined=False)  # a hiker's own point is not listed

    response = hiker_client.get(POINT_URL)

    assert response.status_code == 200
    assert [point["name"] for point in response.json()] == ["Lago Chiaretto", "viso Mozzo"]


def test_custom_point_with_name_of_point_of_interest_is_rejected(hiker_client, session):
    add_point(session, "Viso Mozzo")

    response = hiker_client.post(CUSTOM_POINT_URL, json={"name": "VISO MOZZO"})  # compared ignoring case

    assert response.status_code == 409
    session.expire_all()
    assert len(session.exec(select(Point)).all()) == 1


def test_custom_point_blank_name(hiker_client, session):
    assert hiker_client.post(CUSTOM_POINT_URL, json={"name": "   "}).status_code == 422
    assert session.exec(select(Point)).all() == []