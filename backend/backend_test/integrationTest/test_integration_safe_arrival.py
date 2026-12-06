"""
Integration tests for MH-22 "Confirm safe arrival": POST /hike/{hike_id}/safeArrival.

The hiker marks one of their hikes as safely completed, so the hut knows no follow-up is
needed. A hike not started yet can be confirmed too: it means the hike was cancelled.
The route runs against the real test db created by conftest.py and the real authentication
(the as_warden override is removed: the hiker logs in for real).
Each test inserts only the rows it needs. Run from the backend folder with:

    python -m pytest backend_test/integrationTest/test_integration_safe_arrival.py -v
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.main import app
from app.models import Hike, HikePoint, Point, Roles, User
from app.services.auth import hash_password

HUT_TZ = ZoneInfo("Europe/Rome")
PASSWORD = "password123"


# ---------- Helpers ----------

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


def add_hike(session, hiker_id: int, starts_in: timedelta, points: list[Point] = ()) -> int:
    """A hike of the hiker already saved in the db, going through the points in the given order."""
    start = datetime.now(HUT_TZ) + starts_in
    hike = Hike(hiker_id=hiker_id, name="Trail", destination_name="Summit",
                start_time=start, expected_arrival=start + timedelta(hours=4))
    session.add(hike)
    session.flush()  # gives the hike its id
    hike_id = hike.id
    session.add_all([HikePoint(hike_id=hike_id, point_id=point.id) for point in points])
    session.commit()
    return hike_id


def confirm(client, hike_id: int):
    return client.post(f"/hike/{hike_id}/safeArrival")


def arrived(session, hike_id: int) -> bool:
    session.expire_all()  # read what the api committed
    return session.get(Hike, hike_id).arrived


# ---------- Fixtures ----------

@pytest.fixture(autouse=True)
def real_auth(as_warden):
    """Removes the as_warden override of conftest.py: the real token and role checks run."""
    app.dependency_overrides.clear()


@pytest.fixture
def hiker(session) -> User:
    return add_user(session, "anna.rossi", Roles.HIKER)


@pytest.fixture
def as_hiker(client, hiker):
    return login(client, hiker)


@pytest.fixture
def points(session) -> list[Point]:
    points = [Point(name="Rifugio Sportinia", predefined=True), Point(name="Colle Bourget", predefined=True)]
    session.add_all(points)
    session.commit()
    for point in points:
        session.refresh(point)
    return points


# ---------- Tests: confirm safe arrival ----------

def test_hiker_confirms_safe_arrival(as_hiker, session, hiker, points):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5), [points[1], points[0]])
    other_id = add_hike(session, hiker.id, timedelta(hours=-5))

    response = confirm(as_hiker, hike_id)

    assert response.status_code == 200
    body = response.json()
    assert (body["id"], body["hiker_id"], body["arrived"], body["suggested"]) == (hike_id, hiker.id, True, False)
    assert [point["name"] for point in body["points"]] == ["Colle Bourget", "Rifugio Sportinia"]
    assert arrived(session, hike_id) is True
    assert arrived(session, other_id) is False  # only the requested hike


def test_hike_not_started_yet_can_be_confirmed_as_cancelled(as_hiker, session, hiker):
    hike_id = add_hike(session, hiker.id, timedelta(days=1))

    response = confirm(as_hiker, hike_id)

    assert response.status_code == 200
    assert response.json()["arrived"] is True
    assert arrived(session, hike_id) is True


def test_confirming_twice_keeps_the_hike_arrived(as_hiker, session, hiker):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5))
    assert confirm(as_hiker, hike_id).status_code == 200

    response = confirm(as_hiker, hike_id)

    assert response.status_code == 200
    assert arrived(session, hike_id) is True


def test_arrival_is_shown_in_my_hikes(as_hiker, session, hiker):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5))

    confirm(as_hiker, hike_id)

    [hike] = as_hiker.get("/hike/mine").json()
    assert (hike["id"], hike["arrived"]) == (hike_id, True)


# ---------- Tests: hikes that can't be confirmed ----------

def test_unknown_hike_is_not_found(as_hiker, session, hiker):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5))

    response = confirm(as_hiker, hike_id + 1)

    assert response.status_code == 404
    assert response.json() == {"detail": "Hike not found"}


def test_hike_of_another_hiker_is_not_found(client, session, hiker):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5))
    login(client, add_user(session, "paolo.bianchi", Roles.HIKER))

    response = confirm(client, hike_id)

    assert response.status_code == 404
    assert response.json() == {"detail": "Hike not found"}
    assert arrived(session, hike_id) is False


def test_popular_hike_is_not_found(as_hiker, session):
    popular = Hike(name="Classic", destination_name="Top", duration_minutes=180, suggested=True)
    session.add(popular)
    session.commit()
    hike_id = popular.id

    response = confirm(as_hiker, hike_id)

    assert response.status_code == 404
    assert response.json() == {"detail": "Hike not found"}
    assert arrived(session, hike_id) is False


# ---------- Tests: authentication ----------

def test_anonymous_user_cannot_confirm(client, session, hiker):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5))

    response = confirm(client, hike_id)

    assert response.status_code == 401
    assert arrived(session, hike_id) is False


@pytest.mark.parametrize("role", [Roles.WARDEN, Roles.EMPLOYEE])
def test_staff_cannot_confirm(client, session, hiker, role):
    hike_id = add_hike(session, hiker.id, timedelta(hours=-5))
    login(client, add_user(session, "giulia.ferrero", role))

    response = confirm(client, hike_id)

    assert response.status_code == 403
    assert response.json() == {"detail": "Not enough permissions"}
    assert arrived(session, hike_id) is False