"""
Unit tests of GET /hike/overdue (MH-24 - Identify overdue hikers) in app/routers/hike.py.

The route is called directly with a fake db session: no db, no login.
The authentication and role check (EmployeeOrWarden) is tested in test_unit_require_role.py,
the creation of the notifications (check_overdue_hikes) with its own service.
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import sqlite

from app.models import Hike, Notification, OverdueHikePublic, PartyMember, Point
from app.routers.hike import RETURNED_VISIBLE_HOURS, acknowledge_overdue_hike, get_overdue_hikes

HUT_TIMEZONE = ZoneInfo("Europe/Rome")
STAFF = SimpleNamespace(id=1)


class ExecResult:
    def __init__(self, all=None):
        self._all = [] if all is None else all

    def all(self):
        return self._all


class FakeSession:
    """Gives back the prepared results in order and keeps the queries it received."""

    def __init__(self, results=None):
        self.results = list(results or [])
        self.queries = []
        self.added = []
        self.commits = 0

    def exec(self, query):
        self.queries.append(query)
        return self.results.pop(0)

    def add(self, item):
        self.added.append(item)

    def commit(self):
        self.commits += 1


def overdue_hike(hike_id: int, hiker_id: int, arrival_hour: int) -> Hike:
    return Hike(
        id=hike_id,
        hiker_id=hiker_id,
        name="Lago Nero",
        destination_name="Lago Nero",
        description="via Sportinia",
        start_time=datetime(2030, 1, 1, arrival_hour - 4, 0, tzinfo=HUT_TIMEZONE),
        expected_arrival=datetime(2030, 1, 1, arrival_hour, 0, tzinfo=HUT_TIMEZONE),
    )


def hiker(username: str, emergency_contact: str | None) -> SimpleNamespace:
    name, surname = username.split(".")
    return SimpleNamespace(username=username, name=name.title(), surname=surname.title(),
                           mobile_number="+39 333 345 6789", emergency_contact=emergency_contact)


def sql(query) -> str:
    return query.compile(dialect=sqlite.dialect()).string


# ---------- Tests: response ----------

def test_overdue_hike_has_hiker_contacts_delay_and_ordered_points():
    session = FakeSession([
        ExecResult(all=[(overdue_hike(11, 7, 12), hiker("anna.rossi", "+39 333 876 5432 - Elena Rossi"), 3, False)]),
        ExecResult(all=[
            (11, Point(id=9, name="Sportinia", predefined=True)),
            (11, Point(id=8, name="Lago Nero", predefined=True)),
        ]),
        ExecResult(all=[
            PartyMember(id=1, hike_id=11, name="Marco", surname="Rossi", phone_number="+39 333 123 4567"),
        ]),
    ])

    [result] = get_overdue_hikes(session, STAFF)

    assert isinstance(result, OverdueHikePublic)
    assert (result.id, result.hiker_id, result.arrived, result.suggested) == (11, 7, False, False)
    assert (result.hiker_username, result.hiker_name, result.hiker_surname) == ("anna.rossi", "Anna", "Rossi")
    assert result.hiker_mobile_number == "+39 333 345 6789"
    assert result.emergency_contact == "+39 333 876 5432 - Elena Rossi"
    assert result.missing_hours == 3
    assert result.description == "via Sportinia"
    assert [point.name for point in result.points] == ["Sportinia", "Lago Nero"]
    assert [(member.name, member.surname, member.phone_number) for member in result.party_members] == [
        ("Marco", "Rossi", "+39 333 123 4567"),
    ]


def test_points_go_to_their_own_hike_and_the_query_order_is_kept():
    session = FakeSession([
        ExecResult(all=[
            (overdue_hike(12, 8, 10), hiker("paolo.bianchi", None), 5, False),
            (overdue_hike(11, 7, 12), hiker("anna.rossi", None), 2, False),
        ]),
        ExecResult(all=[
            (11, Point(id=8, name="Lago Nero", predefined=True)),
            (12, Point(id=7, name="Clotes", predefined=True)),
        ]),
        ExecResult(all=[]),
    ])

    result = get_overdue_hikes(session, STAFF)

    assert [(hike.id, hike.missing_hours) for hike in result] == [(12, 5), (11, 2)]
    assert [point.name for point in result[0].points] == ["Clotes"]
    assert [point.name for point in result[1].points] == ["Lago Nero"]
    assert result[0].emergency_contact is None  # the emergency contact is optional


def test_overdue_hike_without_points_has_an_empty_route():
    session = FakeSession([
        ExecResult(all=[(overdue_hike(11, 7, 12), hiker("anna.rossi", None), 2, False)]),
        ExecResult(all=[]),
        ExecResult(all=[]),
    ])

    [result] = get_overdue_hikes(session, STAFF)

    assert result.points == []


def test_returned_hiker_is_sent_with_arrived_true():
    # the hiker confirmed the arrival after the alert: the popup says the emergency is solved
    hike = overdue_hike(11, 7, 12)
    hike.arrived = True
    session = FakeSession([
        ExecResult(all=[(hike, hiker("anna.rossi", None), 4, False)]),
        ExecResult(all=[]),
        ExecResult(all=[]),
    ])

    [result] = get_overdue_hikes(session, STAFF)

    assert (result.id, result.arrived, result.missing_hours) == (11, True, 4)


@pytest.mark.parametrize("notified", [True, False, 1, 0])
def test_notified_is_sent_as_a_boolean(notified):
    # sqlite gives back min() of a boolean column as 0 or 1
    session = FakeSession([
        ExecResult(all=[(overdue_hike(11, 7, 12), hiker("anna.rossi", None), 3, notified)]),
        ExecResult(all=[]),
        ExecResult(all=[]),
    ])

    [result] = get_overdue_hikes(session, STAFF)

    assert result.notified is bool(notified)


def test_no_overdue_hike_gives_an_empty_list_without_loading_points():
    session = FakeSession([ExecResult(all=[])])

    assert get_overdue_hikes(session, STAFF) == []
    assert len(session.queries) == 1  # related hike data isn't queried when there are no hikes


# ---------- Tests: query ----------

def test_query_only_takes_flagged_hikes_arrived_first_and_most_late_first():
    session = FakeSession([ExecResult(all=[])])

    get_overdue_hikes(session, STAFF)

    query = sql(session.queries[0])
    # the delay is the latest notification of each hike: only hikes with a notification are joined
    assert "max(notification.missing_hours)" in query
    # acknowledged only when every notification was: a newer one is not
    assert "min(notification.notified)" in query
    assert "GROUP BY notification.hike_id" in query
    assert "JOIN (SELECT" in query and "LEFT OUTER JOIN" not in query
    # popular hikes are never someone's hike
    assert "hike.suggested = 0" in query
    # still missing, or arrived recently (solved emergency)
    assert "hike.arrived = 0 OR hike.expected_arrival >" in query
    assert "ORDER BY hike.arrived DESC, anon_1.missing_hours DESC, hike.expected_arrival" in query


def test_query_keeps_solved_emergencies_only_for_the_visible_window():
    session = FakeSession([ExecResult(all=[])])
    before = datetime.now(timezone.utc)

    get_overdue_hikes(session, STAFF)

    after = datetime.now(timezone.utc)
    params = session.queries[0].compile(dialect=sqlite.dialect()).params.values()
    [since] = [value for value in params if isinstance(value, datetime)]
    window = timedelta(hours=RETURNED_VISIBLE_HOURS)
    assert before - window <= since <= after - window


# ---------- Tests: POST /hike/{id}/overdue/ack ----------

def test_ack_marks_every_notification_of_the_hike_and_commits():
    notifications = [Notification(id=1, hike_id=11, missing_hours=2),
                     Notification(id=2, hike_id=11, missing_hours=3, notified=True)]
    session = FakeSession([ExecResult(all=notifications)])

    assert acknowledge_overdue_hike(11, session, STAFF) is None

    assert all(notification.notified for notification in notifications)
    assert session.added == notifications
    assert session.commits == 1


def test_ack_only_reads_the_notifications_of_that_hike():
    session = FakeSession([ExecResult(all=[Notification(id=1, hike_id=11, missing_hours=2)])])

    acknowledge_overdue_hike(11, session, STAFF)

    query = session.queries[0].compile(dialect=sqlite.dialect())
    assert "WHERE notification.hike_id = ?" in query.string
    assert list(query.params.values()) == [11]


def test_ack_of_a_hike_without_notifications_is_not_found_and_writes_nothing():
    session = FakeSession([ExecResult(all=[])])

    with pytest.raises(HTTPException) as error:
        acknowledge_overdue_hike(99, session, STAFF)

    assert error.value.status_code == 404
    assert error.value.detail == "No overdue notification for this hike"
    assert session.added == [] and session.commits == 0
