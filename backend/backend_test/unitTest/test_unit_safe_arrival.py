"""
Unit tests for MH-22 "Confirm safe arrival": set_safe_arrival (POST /hike/{hike_id}/safeArrival).

The route function is called directly with a MagicMock session, so these tests never touch the
db. The role check (require_role) and the real db are tested in
integrationTest/test_integration_safe_arrival.py. Run from the backend folder with:

    python -m pytest backend_test/unitTest/test_unit_safe_arrival.py -v
"""
from datetime import datetime
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException

from app.models import CurrentUser, Hike, PartyMember, Point, Roles, User
import app.routers.hike as hike_router
from app.routers.hike import set_safe_arrival
from app.services.notification import send_hike_arrived

HUT_TZ = ZoneInfo("Europe/Rome")
HIKE_ID = 11


# ---------- Fixtures ----------

@pytest.fixture
def hiker():
    return CurrentUser(id=7, username="anna.rossi", role=Roles.HIKER)


@pytest.fixture
def hike(hiker):
    # starts in 2030: a hike not started yet can be confirmed too (it means cancelled)
    return Hike(id=HIKE_ID, hiker_id=hiker.id, name="Trail", destination_name="Summit",
                start_time=datetime(2030, 1, 1, 8, 0, tzinfo=HUT_TZ),
                expected_arrival=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TZ))


@pytest.fixture
def mock_session():
    """A fake Session: by default the hike is not found, has no points and no overdue alert."""
    session = MagicMock()
    session.exec.return_value.first.return_value = None
    session.exec.return_value.all.return_value = []
    session.exec.return_value.rowcount = 0  # the UPDATE of the alerts changes nothing
    return session


@pytest.fixture
def tasks():
    return MagicMock()  # FastAPI's BackgroundTasks


# ---------- Tests ----------

def test_marks_the_hike_as_arrived(mock_session, hiker, hike, tasks):
    mock_session.exec.return_value.first.return_value = hike

    result = set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    assert hike.arrived is True
    mock_session.add.assert_called_once_with(hike)
    mock_session.commit.assert_called_once()
    assert (result.id, result.hiker_id, result.arrived) == (HIKE_ID, hiker.id, True)


def test_returns_the_points_and_the_party_of_the_hike(mock_session, hiker, hike, tasks):
    # one result per query, in the order the route runs them: hike, alerts reset, points, party members
    found, reset, points, party = MagicMock(), MagicMock(), MagicMock(), MagicMock()
    reset.rowcount = 0  # never overdue: no email
    found.first.return_value = hike
    points.all.return_value = [
        (HIKE_ID, Point(id=2, name="Colle Bourget", predefined=True)),
        (HIKE_ID, Point(id=1, name="Rifugio Sportinia", predefined=True)),
    ]
    party.all.return_value = [PartyMember(id=1, hike_id=HIKE_ID, name="Marco", surname="Verdi")]
    mock_session.exec.side_effect = [found, reset, points, party]

    result = set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    assert [point.name for point in result.points] == ["Colle Bourget", "Rifugio Sportinia"]
    assert [(m.name, m.surname) for m in result.party_members] == [("Marco", "Verdi")]


def test_looks_only_among_the_hikers_own_hikes(mock_session, hiker, hike, tasks):
    mock_session.exec.return_value.first.return_value = hike

    set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    query = mock_session.exec.call_args_list[0].args[0]
    assert sorted(query.compile().params.values()) == [hiker.id, HIKE_ID]  # hike id and hiker id


def test_shows_the_staff_popup_again_for_an_overdue_hike(mock_session, hiker, hike, tasks):
    mock_session.exec.return_value.first.return_value = hike

    set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    # the hike's alerts become unseen again: one UPDATE, only on that hike
    [reset] = [call.args[0] for call in mock_session.exec.call_args_list
               if str(call.args[0]).startswith("UPDATE notification")]
    assert "WHERE notification.hike_id = :hike_id_1" in str(reset)
    assert reset.compile().params == {"notified": False, "hike_id_1": HIKE_ID}
    mock_session.commit.assert_called_once()


def test_hike_never_overdue_sends_no_email(mock_session, hiker, hike, tasks):
    mock_session.exec.return_value.first.return_value = hike

    set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    tasks.add_task.assert_not_called()


def test_overdue_hike_emails_the_wardens_after_the_commit(mock_session, hiker, hike, tasks, monkeypatch):
    mock_session.exec.return_value.first.return_value = hike
    mock_session.exec.return_value.rowcount = 2  # the hike had two overdue alerts
    monkeypatch.setattr(hike_router, "warden_emails", lambda session: ["warden@hut.example"])
    mock_session.get.return_value = User(id=hiker.id, username=hiker.username, name="Anna",
                                         surname="Rossi", mobile_number="+39 333 123 4567")
    order = MagicMock()
    order.attach_mock(mock_session.commit, "commit")
    order.attach_mock(tasks.add_task, "add_task")

    set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    assert [call[0] for call in order.mock_calls] == ["commit", "add_task"]
    send, recipients, alert = tasks.add_task.call_args.args
    assert send is send_hike_arrived
    assert recipients == ["warden@hut.example"]
    assert (alert.hike_id, alert.hike_name, alert.destination_name) == (HIKE_ID, "Trail", "Summit")
    assert alert.expected_arrival == hike.expected_arrival
    assert (alert.hiker_name, alert.hiker_mobile) == ("Anna Rossi", "+39 333 123 4567")


def test_failed_alert_reset_rolls_back_the_arrival(mock_session, hiker, hike, tasks):
    # the hike and its alerts are saved together: if the UPDATE fails, nothing is committed or emailed
    mock_session.exec.side_effect = [MagicMock(first=MagicMock(return_value=hike)), RuntimeError("db down")]

    with pytest.raises(RuntimeError):
        set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    mock_session.commit.assert_not_called()
    mock_session.rollback.assert_called_once()
    tasks.add_task.assert_not_called()


def test_hike_not_found(mock_session, hiker, tasks):
    # unknown, of another hiker or popular (no hiker): the query finds nothing
    with pytest.raises(HTTPException) as exc:
        set_safe_arrival(HIKE_ID, mock_session, hiker, tasks)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Hike not found"
    mock_session.add.assert_not_called()
    mock_session.commit.assert_not_called()
    assert mock_session.exec.call_count == 1  # no alert changed
    tasks.add_task.assert_not_called()