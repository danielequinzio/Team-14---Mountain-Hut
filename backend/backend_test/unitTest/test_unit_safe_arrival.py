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

from app.models import CurrentUser, Hike, Point, Roles, PartyMember
from app.routers.hike import set_safe_arrival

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
    """A fake Session: by default the hike is not found and has no points."""
    session = MagicMock()
    session.exec.return_value.first.return_value = None
    session.exec.return_value.all.return_value = []
    return session


# ---------- Tests ----------

def test_marks_the_hike_as_arrived(mock_session, hiker, hike):
    mock_session.exec.return_value.first.return_value = hike

    result = set_safe_arrival(HIKE_ID, mock_session, hiker)

    assert hike.arrived is True
    mock_session.add.assert_called_once_with(hike)
    mock_session.commit.assert_called_once()
    assert (result.id, result.hiker_id, result.arrived) == (HIKE_ID, hiker.id, True)


def test_returns_the_points_and_the_party_of_the_hike(mock_session, hiker, hike):
    # one result per query, in the order the route runs them: hike, points, party members
    found, points, party = MagicMock(), MagicMock(), MagicMock()
    found.first.return_value = hike
    points.all.return_value = [
        (HIKE_ID, Point(id=2, name="Colle Bourget", predefined=True)),
        (HIKE_ID, Point(id=1, name="Rifugio Sportinia", predefined=True)),
    ]
    party.all.return_value = [PartyMember(id=1, hike_id=HIKE_ID, name="Marco", surname="Verdi")]
    mock_session.exec.side_effect = [found, points, party]

    result = set_safe_arrival(HIKE_ID, mock_session, hiker)

    assert [point.name for point in result.points] == ["Colle Bourget", "Rifugio Sportinia"]
    assert [(m.name, m.surname) for m in result.party_members] == [("Marco", "Verdi")]


def test_looks_only_among_the_hikers_own_hikes(mock_session, hiker, hike):
    mock_session.exec.return_value.first.return_value = hike

    set_safe_arrival(HIKE_ID, mock_session, hiker)

    query = mock_session.exec.call_args_list[0].args[0]
    assert sorted(query.compile().params.values()) == [hiker.id, HIKE_ID]  # hike id and hiker id


def test_hike_not_found(mock_session, hiker):
    # unknown, of another hiker or popular (no hiker): the query finds nothing
    with pytest.raises(HTTPException) as exc:
        set_safe_arrival(HIKE_ID, mock_session, hiker)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Hike not found"
    mock_session.add.assert_not_called()
    mock_session.commit.assert_not_called()