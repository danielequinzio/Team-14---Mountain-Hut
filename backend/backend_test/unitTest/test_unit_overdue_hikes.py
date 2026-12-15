"""
Unit tests of GET /hike/overdue (MH-24 - Identify overdue hikers) in app/routers/hike.py.

The route is called directly with a fake db session: no db, no login.
The authentication and role check (EmployeeOrWarden) is tested in test_unit_require_role.py,
the creation of the notifications (check_overdue_hikes) with its own service.
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy.dialects import sqlite

from app.models import Hike, OverdueHikePublic, PartyMember, Point
from app.routers.hike import RETURNED_VISIBLE_HOURS, get_overdue_hikes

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

    def exec(self, query):
        self.queries.append(query)
        return self.results.pop(0)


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
        ExecResult(all=[(overdue_hike(11, 7, 12), hiker("anna.rossi", "+39 333 876 5432 - Elena Rossi"), 3)]),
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
            (overdue_hike(12, 8, 10), hiker("paolo.bianchi", None), 5),
            (overdue_hike(11, 7, 12), hiker("anna.rossi", None), 2),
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
        ExecResult(all=[(overdue_hike(11, 7, 12), hiker("anna.rossi", None), 2)]),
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
        ExecResult(all=[(hike, hiker("anna.rossi", None), 4)]),
        ExecResult(all=[]),
        ExecResult(all=[]),
    ])

    [result] = get_overdue_hikes(session, STAFF)

    assert (result.id, result.arrived, result.missing_hours) == (11, True, 4)


def test_no_overdue_hike_gives_an_empty_list_without_loading_points():
    session = FakeSession([ExecResult(all=[])])

    assert get_overdue_hikes(session, STAFF) == []
    assert len(session.queries) == 1  # related hike data isn't queried when there are no hikes


# ---------- Tests: query ----------

def test_query_only_takes_flagged_hikes_missing_first_and_most_late_first():
    session = FakeSession([ExecResult(all=[])])

    get_overdue_hikes(session, STAFF)

    query = sql(session.queries[0])
    # the delay is the latest notification of each hike: only hikes with a notification are joined
    assert "max(notification.missing_hours)" in query
    assert "GROUP BY notification.hike_id" in query
    assert "JOIN (SELECT" in query and "LEFT OUTER JOIN" not in query
    # popular hikes are never someone's hike
    assert "hike.suggested = 0" in query
    # still missing, or arrived recently (solved emergency)
    assert "hike.arrived = 0 OR hike.expected_arrival >" in query
    assert "ORDER BY hike.arrived, anon_1.missing_hours DESC, hike.expected_arrival" in query


def test_query_keeps_solved_emergencies_only_for_the_visible_window():
    session = FakeSession([ExecResult(all=[])])
    before = datetime.now(timezone.utc)

    get_overdue_hikes(session, STAFF)

    after = datetime.now(timezone.utc)
    params = session.queries[0].compile(dialect=sqlite.dialect()).params.values()
    [since] = [value for value in params if isinstance(value, datetime)]
    window = timedelta(hours=RETURNED_VISIBLE_HOURS)
    assert before - window <= since <= after - window