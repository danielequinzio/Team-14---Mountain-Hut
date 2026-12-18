"""
Integration tests of GET /hike/overdue (MH-24 - Identify overdue hikers).

The staff page polls this route to show the pop-ups of MH-24:
- a hike is listed once check_overdue_hikes has sent its first notification (2 hours of delay),
  with the delay of the latest notification ("arrived": false, the hiker is missing);
- when the hiker confirms the safe arrival after the alert, the hike stays listed with
  "arrived": true (the emergency is solved) for RETURNED_VISIBLE_HOURS from its expected arrival.

The route runs against the real test db created by conftest.py and the real authentication
(the as_warden override is removed: every user logs in for real). The scheduler doesn't run
(the client isn't used as a context manager): the notifications are inserted by the tests,
or created by calling check_overdue_hikes directly. SMTP_HOST is empty: no email is sent.
Run from the backend folder with:
    python -m pytest backend_test/integrationTest/test_integration_overdue_hikes.py -v
"""
from datetime import datetime, timedelta

import pytest
from sqlmodel import select

from app.main import app
from app.models import Hike, HikePoint, Notification, PartyMember, Point, Roles, User
from app.models.hike import HUT_TIMEZONE
import app.routers.hike as hike_router
import app.services.hike as hike_service
from app.routers.hike import RETURNED_VISIBLE_HOURS
from app.services.auth import hash_password
from app.services.hike import check_overdue_hikes

URL = "/hike/overdue"
PASSWORD = "password123"


# ---------- Helpers ----------

def add_user(session, username: str, role: Roles = Roles.HIKER, emergency_contact: str | None = None) -> User:
    name, surname = username.split(".")
    user = User(username=username, name=name.title(), surname=surname.title(),
                email=f"{username}@mail.example", mobile_number="+39 333 000 0000",
                emergency_contact=emergency_contact, password_hash=hash_password(PASSWORD), role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def login(client, user: User):
    """Real login: the client keeps the session cookie for the next requests."""
    response = client.post("/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200
    return client


def add_hike(session, hiker: User, late: timedelta, points: list[Point] = (), arrived=False) -> int:
    """A hike of the hiker that should have ended `late` ago, through the points in the given order."""
    expected_arrival = datetime.now(HUT_TIMEZONE) - late
    hike = Hike(hiker_id=hiker.id, name="Lago Nero", destination_name="Lago Nero",
                start_time=expected_arrival - timedelta(hours=5), expected_arrival=expected_arrival,
                arrived=arrived)
    session.add(hike)
    session.flush()  # gives the hike its id
    hike_id = hike.id
    session.add_all([HikePoint(hike_id=hike_id, point_id=point.id) for point in points])
    session.commit()
    return hike_id


def notify(session, hike_id: int, *hours: int) -> None:
    """The notifications check_overdue_hikes would have sent for the hike."""
    session.add_all([Notification(hike_id=hike_id, missing_hours=missing) for missing in hours])
    session.commit()


def overdue(client) -> list[dict]:
    response = client.get(URL)
    assert response.status_code == 200
    return response.json()


# ---------- Fixtures ----------

@pytest.fixture(autouse=True)
def real_auth(as_warden):
    """Removes the as_warden override of conftest.py: the real token and role checks run."""
    app.dependency_overrides.clear()


@pytest.fixture
def hiker(session) -> User:
    return add_user(session, "anna.rossi", emergency_contact="+39 333 876 5432 - Elena Rossi")


@pytest.fixture
def staff_client(client, session):
    return login(client, add_user(session, "luca.bonetti", Roles.WARDEN))


@pytest.fixture
def points(session) -> list[Point]:
    points = [Point(name="Sportinia", predefined=True), Point(name="Lago Nero", predefined=True)]
    session.add_all(points)
    session.commit()
    for point in points:
        session.refresh(point)
    return points


# ---------- Tests: authentication and roles ----------

def test_anonymous_user_is_rejected(client):
    assert client.get(URL).status_code == 401


def test_hiker_cannot_see_overdue_hikes(client, session, hiker):
    notify(session, add_hike(session, hiker, timedelta(hours=3)), 2, 3)
    login(client, hiker)

    response = client.get(URL)

    assert response.status_code == 403
    assert response.json() == {"detail": "Not enough permissions"}


@pytest.mark.parametrize("role", [Roles.WARDEN, Roles.EMPLOYEE])
def test_staff_sees_the_overdue_hike_with_what_is_needed_to_act(client, session, hiker, points, role):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10), [points[1], points[0]])
    member = PartyMember(hike_id=hike_id, name="Marco", surname="Rossi", phone_number="+39 333 123 4567")
    session.add(member)
    session.commit()
    notify(session, hike_id, 2, 3)
    login(client, add_user(session, "giulia.ferrero", role))

    [hike] = overdue(client)

    assert (hike["id"], hike["hiker_id"], hike["arrived"], hike["suggested"]) == (hike_id, hiker.id, False, False)
    assert (hike["name"], hike["destination_name"]) == ("Lago Nero", "Lago Nero")
    assert (hike["hiker_username"], hike["hiker_name"], hike["hiker_surname"]) == ("anna.rossi", "Anna", "Rossi")
    assert hike["hiker_mobile_number"] == "+39 333 000 0000"
    assert hike["emergency_contact"] == "+39 333 876 5432 - Elena Rossi"
    assert hike["missing_hours"] == 3  # the latest notification
    assert [point["name"] for point in hike["points"]] == ["Lago Nero", "Sportinia"]
    assert hike["party_members"] == [{
        "id": member.id,
        "name": "Marco",
        "surname": "Rossi",
        "phone_number": "+39 333 123 4567",
    }]


# ---------- Tests: which hikes are overdue ----------

def test_no_overdue_hike_gives_an_empty_list_that_is_never_cached(staff_client):
    response = staff_client.get(URL)

    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["Cache-Control"] == "no-store"


def test_hikes_not_flagged_yet_are_not_overdue(staff_client, session, hiker):
    add_hike(session, hiker, timedelta(hours=1))           # late, but within the 2 hours
    add_hike(session, hiker, timedelta(hours=-2))          # still on the way
    add_hike(session, hiker, timedelta(hours=2, minutes=5))  # late, the job hasn't run yet

    assert overdue(staff_client) == []


def test_hike_arrived_without_any_alert_was_never_an_emergency(staff_client, session, hiker):
    add_hike(session, hiker, timedelta(hours=3), arrived=True)

    assert overdue(staff_client) == []


def test_hike_stays_overdue_after_the_last_notification(staff_client, session, hiker):
    # after 6 hours no more notifications are sent, but the hiker is still missing
    notify(session, add_hike(session, hiker, timedelta(hours=9)), 2, 3, 4, 5, 6)

    [hike] = overdue(staff_client)

    assert hike["missing_hours"] == 6


def test_most_late_hikes_come_first(staff_client, session, hiker):
    other = add_user(session, "paolo.bianchi")
    two_hours = add_hike(session, hiker, timedelta(hours=2, minutes=30))
    five_hours = add_hike(session, other, timedelta(hours=5, minutes=30))
    two_hours_earlier = add_hike(session, other, timedelta(hours=2, minutes=50))
    notify(session, two_hours, 2)
    notify(session, five_hours, 2, 3, 4, 5)
    notify(session, two_hours_earlier, 2)

    result = overdue(staff_client)

    # same delay: the one that should have arrived first comes first
    assert [(hike["id"], hike["missing_hours"]) for hike in result] == [
        (five_hours, 5), (two_hours_earlier, 2), (two_hours, 2),
    ]


# ---------- Tests: safe arrival after the alert (emergency solved) ----------

def test_safe_arrival_after_the_alert_marks_the_emergency_solved(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    other_id = add_hike(session, add_user(session, "paolo.bianchi"), timedelta(hours=4, minutes=10))
    notify(session, hike_id, 2, 3)
    notify(session, other_id, 2, 3, 4)
    staff = add_user(session, "luca.bonetti", Roles.WARDEN)

    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    result = overdue(login(client, staff))
    # the hiker who arrived comes first, even if less late than the one still missing; only the confirmed hike changed
    assert [(hike["id"], hike["arrived"], hike["missing_hours"]) for hike in result] == [
        (hike_id, True, 3), (other_id, False, 4),
    ]


def test_safe_arrival_stops_the_notifications(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    notify(session, hike_id, 2, 3)
    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    check_overdue_hikes()

    session.expire_all()  # read what the job committed
    hours = session.exec(select(Notification.missing_hours).where(Notification.hike_id == hike_id)).all()
    assert sorted(hours) == [2, 3]


def test_solved_emergency_leaves_the_list_after_the_visible_window(staff_client, session, hiker):
    old = add_hike(session, hiker, timedelta(hours=RETURNED_VISIBLE_HOURS + 1), arrived=True)
    recent = add_hike(session, hiker, timedelta(hours=RETURNED_VISIBLE_HOURS - 1), arrived=True)
    notify(session, old, 2, 3, 4, 5, 6)
    notify(session, recent, 2, 3, 4, 5, 6)

    assert [hike["id"] for hike in overdue(staff_client)] == [recent]


def test_missing_hiker_stays_in_the_list_after_the_visible_window(staff_client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=RETURNED_VISIBLE_HOURS + 1))
    notify(session, hike_id, 2, 3, 4, 5, 6)

    [hike] = overdue(staff_client)

    assert (hike["id"], hike["arrived"]) == (hike_id, False)


# ---------- Tests: with the notification job ----------

def test_hike_flagged_by_the_job_is_listed_with_the_same_delay(staff_client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    add_hike(session, hiker, timedelta(hours=1))  # not late enough for the job

    check_overdue_hikes()

    [hike] = overdue(staff_client)
    assert (hike["id"], hike["missing_hours"]) == (hike_id, 3)


def test_job_includes_party_members_in_overdue_email_data(session, hiker, monkeypatch):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    session.add_all([
        PartyMember(hike_id=hike_id, name="Marco", surname="Rossi", phone_number="+39 333 111 2222"),
        PartyMember(hike_id=hike_id, name="Sara", surname="Neri"),
    ])
    session.commit()
    sent_alerts = []
    monkeypatch.setattr(hike_service, "send_overdue_alert", lambda recipients, alert: sent_alerts.append(alert))

    check_overdue_hikes()

    [alert] = sent_alerts
    assert [(member.name, member.surname, member.phone_number) for member in alert.party_members] == [
        ("Marco", "Rossi", "+39 333 111 2222"),
        ("Sara", "Neri", None),
    ]

# ---------- Tests: "Got it" (POST /hike/{id}/overdue/ack) ----------

def ack_url(hike_id: int) -> str:
    return f"/hike/{hike_id}/overdue/ack"


def notified_flags(session, hike_id: int) -> list[bool]:
    session.expire_all()  # read what the route committed
    return list(session.exec(
        select(Notification.notified)
        .where(Notification.hike_id == hike_id)
        .order_by(Notification.missing_hours)
    ).all())


def test_new_overdue_hike_is_not_notified(staff_client, session, hiker):
    notify(session, add_hike(session, hiker, timedelta(hours=3)), 2, 3)

    [hike] = overdue(staff_client)

    assert hike["notified"] is False


def test_anonymous_user_cannot_acknowledge(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3))
    notify(session, hike_id, 2, 3)

    assert client.post(ack_url(hike_id)).status_code == 401
    assert notified_flags(session, hike_id) == [False, False]


def test_hiker_cannot_acknowledge(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3))
    notify(session, hike_id, 2, 3)
    login(client, hiker)

    response = client.post(ack_url(hike_id))

    assert response.status_code == 403
    assert notified_flags(session, hike_id) == [False, False]


@pytest.mark.parametrize("role", [Roles.WARDEN, Roles.EMPLOYEE])
def test_staff_acknowledges_every_notification_of_the_hike(client, session, hiker, role):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    notify(session, hike_id, 2, 3)
    login(client, add_user(session, "giulia.ferrero", role))

    response = client.post(ack_url(hike_id))

    assert response.status_code == 204
    assert response.content == b""
    assert notified_flags(session, hike_id) == [True, True]
    [hike] = overdue(client)
    assert (hike["id"], hike["notified"]) == (hike_id, True)  # still listed, marked as seen


def test_ack_only_changes_that_hike(staff_client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    other_id = add_hike(session, add_user(session, "paolo.bianchi"), timedelta(hours=2, minutes=10))
    notify(session, hike_id, 2, 3)
    notify(session, other_id, 2)

    assert staff_client.post(ack_url(hike_id)).status_code == 204

    assert notified_flags(session, other_id) == [False]
    assert {hike["id"]: hike["notified"] for hike in overdue(staff_client)} == {
        hike_id: True, other_id: False,
    }


def test_ack_twice_is_fine(staff_client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3))
    notify(session, hike_id, 2, 3)

    assert staff_client.post(ack_url(hike_id)).status_code == 204
    assert staff_client.post(ack_url(hike_id)).status_code == 204

    assert notified_flags(session, hike_id) == [True, True]


def test_ack_of_a_hike_without_notifications_is_not_found(staff_client, session, hiker):
    not_flagged = add_hike(session, hiker, timedelta(hours=1))

    for hike_id in (not_flagged, 9999):
        response = staff_client.post(ack_url(hike_id))
        assert response.status_code == 404
        assert response.json() == {"detail": "No overdue notification for this hike"}


def test_a_newer_notification_shows_the_popup_again(staff_client, session, hiker):
    # the hiker is still missing an hour after "Got it": the new alert is not acknowledged yet
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    notify(session, hike_id, 2)
    assert staff_client.post(ack_url(hike_id)).status_code == 204

    check_overdue_hikes()  # sends the 3-hour notification

    assert notified_flags(session, hike_id) == [True, False]
    [hike] = overdue(staff_client)
    assert (hike["missing_hours"], hike["notified"]) == (3, False)


# ---------- Tests: popup for the safe arrival after the alert ----------

def test_safe_arrival_shows_the_popup_again_for_an_acknowledged_alert(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    notify(session, hike_id, 2, 3)
    staff = add_user(session, "luca.bonetti", Roles.WARDEN)
    assert login(client, staff).post(ack_url(hike_id)).status_code == 204

    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    assert notified_flags(session, hike_id) == [False, False]
    [hike] = overdue(login(client, staff))
    assert (hike["id"], hike["arrived"], hike["notified"]) == (hike_id, True, False)

    # "Got it" on the arrived popup hides it for good
    assert client.post(ack_url(hike_id)).status_code == 204
    [hike] = overdue(client)
    assert (hike["arrived"], hike["notified"]) == (True, True)


def test_safe_arrival_only_resets_the_alerts_of_that_hike(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    other_id = add_hike(session, add_user(session, "paolo.bianchi"), timedelta(hours=2, minutes=10))
    notify(session, hike_id, 2)
    notify(session, other_id, 2)
    staff_client = login(client, add_user(session, "luca.bonetti", Roles.WARDEN))
    for acked in (hike_id, other_id):
        assert staff_client.post(ack_url(acked)).status_code == 204

    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    assert notified_flags(session, hike_id) == [False]
    assert notified_flags(session, other_id) == [True]


def test_safe_arrival_without_any_alert_shows_no_popup(client, session, hiker):
    hike_id = add_hike(session, hiker, timedelta(hours=1))
    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    assert notified_flags(session, hike_id) == []
    assert overdue(login(client, add_user(session, "luca.bonetti", Roles.WARDEN))) == []


# ---------- Tests: "arrived safely" email to the wardens ----------

@pytest.fixture
def arrival_emails(monkeypatch) -> list[tuple[list[str], object]]:
    """What the route queues for send_hike_arrived (TestClient runs background tasks at once)."""
    sent = []
    monkeypatch.setattr(hike_router, "send_hike_arrived", lambda recipients, alert: sent.append((recipients, alert)))
    return sent


def test_safe_arrival_of_an_overdue_hike_emails_every_warden(client, session, hiker, arrival_emails):
    hike_id = add_hike(session, hiker, timedelta(hours=3, minutes=10))
    notify(session, hike_id, 2, 3)
    add_user(session, "luca.bonetti", Roles.WARDEN)
    add_user(session, "sara.galli", Roles.WARDEN)
    add_user(session, "giulia.ferrero", Roles.EMPLOYEE)  # employees get no email

    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    [(recipients, alert)] = arrival_emails
    assert sorted(recipients) == [f"{name}@mail.example" for name in ("luca.bonetti", "sara.galli")]
    assert (alert.hike_id, alert.hike_name) == (hike_id, "Lago Nero")
    assert alert.hiker_name == f"{hiker.name} {hiker.surname}"
    assert alert.arrived_at - alert.expected_arrival >= timedelta(hours=3, minutes=10)


def test_safe_arrival_without_any_alert_emails_nobody(client, session, hiker, arrival_emails):
    hike_id = add_hike(session, hiker, timedelta(hours=1))
    add_user(session, "luca.bonetti", Roles.WARDEN)

    assert login(client, hiker).post(f"/hike/{hike_id}/safeArrival").status_code == 200

    assert arrival_emails == []
