from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException

from app.models import (
    ActiveHikePublic,
    Hike,
    HikeCopy,
    HikeCreate,
    HikePoint,
    Point,
    PopularHikeCreate,
)
from app.routers.hike import (
    _check_hike_times,
    copy_popular_hike,
    create_hike,
    create_popular_hike,
    get_my_hikes,
    get_active_hikes,
    get_popular_hikes,
)


HUT_TIMEZONE = ZoneInfo("Europe/Rome")


class ExecResult:
    def __init__(self, first=None, all=None):
        self._first = first
        self._all = [] if all is None else all

    def first(self):
        return self._first

    def all(self):
        return self._all


class FakeSession:
    def __init__(self, results=None, objects=None):
        self.results = list(results or [])
        self.objects = objects or {}
        self.added = []

    def exec(self, query):
        return self.results.pop(0)

    def get(self, model, identifier):
        return self.objects.get(identifier)

    def add(self, item):
        self.added.append(item)

    def add_all(self, items):
        self.added.extend(items)

    def flush(self):
        for item in self.added:
            if getattr(item, "id", None) is None:
                item.id = 200

    def commit(self):
        pass

    def rollback(self):
        pass

    def refresh(self, item):
        pass


def hike_create(point_ids=None):
    return HikeCreate(
        name="Trail",
        destination_name="Summit",
        start_time=datetime(2030, 1, 1, 8, 0, tzinfo=HUT_TIMEZONE),
        expected_arrival=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
        point_ids=point_ids,
    )


def test_load_points_reports_missing_ids():
    from app.routers.hike import _load_points

    session = FakeSession([ExecResult(all=[Point(id=1, name="A", predefined=True)])])

    with pytest.raises(HTTPException) as exc:
        _load_points(session, [1, 99])

    assert exc.value.status_code == 404
    assert exc.value.detail == "Points not found: [99]"


def test_hike_times_reject_departure_in_the_past_before_querying():
    session = FakeSession()
    start_time = datetime.now(HUT_TIMEZONE) - timedelta(minutes=1)

    with pytest.raises(HTTPException) as exc:
        _check_hike_times(
            session,
            7,
            start_time,
            start_time + timedelta(hours=1),
        )

    assert exc.value.status_code == 422
    assert exc.value.detail == "The hike must be registered before its departure"
    assert session.results == []


def test_hike_times_reject_an_overlapping_hike():
    now = datetime.now(HUT_TIMEZONE)
    existing = Hike(
        id=11,
        hiker_id=7,
        name="Existing",
        destination_name="Lake",
        start_time=now + timedelta(hours=1),
        expected_arrival=now + timedelta(hours=3),
    )
    session = FakeSession([ExecResult(first=existing)])

    with pytest.raises(HTTPException) as exc:
        _check_hike_times(
            session,
            7,
            now + timedelta(hours=2),
            now + timedelta(hours=4),
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "The hike overlaps with another hike of yours"


def test_create_hike_saves_hiker_and_points_in_requested_order():
    points = [
        Point(id=2, name="Second", predefined=True),
        Point(id=1, name="First", predefined=True),
    ]
    session = FakeSession([ExecResult(first=None), ExecResult(all=points)])

    result = create_hike(hike_create([2, 1]), session, SimpleNamespace(id=7))

    assert result.hiker_id == 7
    assert [point.id for point in result.points] == [2, 1]
    hikes = [item for item in session.added if isinstance(item, Hike)]
    hike_points = [item for item in session.added if isinstance(item, HikePoint)]
    assert len(hikes) == 1
    assert len(hike_points) == 2
    assert [item.point_id for item in hike_points] == [2, 1]


def test_create_hike_accepts_no_points():
    session = FakeSession([ExecResult(first=None)])

    result = create_hike(hike_create(None), session, SimpleNamespace(id=7))

    assert result.points == []
    assert len([item for item in session.added if isinstance(item, HikePoint)]) == 0


def test_create_popular_hike_rejects_duplicate_name():
    existing = Hike(id=4, name="Classic", destination_name="Top", suggested=True)
    session = FakeSession([ExecResult(first=existing)])
    data = PopularHikeCreate(name="classic", destination_name="Top", duration_minutes=180, point_ids=[1])

    with pytest.raises(HTTPException) as exc:
        create_popular_hike(data, session, SimpleNamespace(id=1))

    assert exc.value.status_code == 409
    assert exc.value.detail == "A popular hike with this name already exists"


def test_create_popular_hike_rejects_custom_points():
    session = FakeSession([
        ExecResult(first=None),
        ExecResult(all=[Point(id=8, name="Custom", predefined=False)]),
    ])
    data = PopularHikeCreate(name="Classic", destination_name="Top", duration_minutes=180, point_ids=[8])

    with pytest.raises(HTTPException) as exc:
        create_popular_hike(data, session, SimpleNamespace(id=1))

    assert exc.value.status_code == 422
    assert exc.value.detail == "Not points of interest: [8]"


def test_create_popular_hike_saves_template_and_predefined_points():
    session = FakeSession([
        ExecResult(first=None),
        ExecResult(all=[Point(id=8, name="Refuge", predefined=True)]),
    ])
    data = PopularHikeCreate(name="Classic", destination_name="Top", duration_minutes=180, point_ids=[8])

    result = create_popular_hike(data, session, SimpleNamespace(id=1))

    assert result.name == "Classic"
    assert result.duration_minutes == 180
    assert [point.id for point in result.points] == [8]
    assert any(isinstance(item, Hike) and item.suggested for item in session.added)


def test_get_popular_hikes_returns_suggested_hikes_and_their_points():
    popular = Hike(id=10, name="Classic", destination_name="Top", duration_minutes=180, suggested=True)
    session = FakeSession([
        ExecResult(all=[popular]),
        ExecResult(all=[(10, Point(id=8, name="Refuge", predefined=True))]),
    ])

    result = get_popular_hikes(session, SimpleNamespace(id=1))

    assert len(result) == 1
    assert result[0].id == 10
    assert [point.name for point in result[0].points] == ["Refuge"]


def test_get_my_hikes_filters_through_the_hiker_id():
    mine = Hike(
        id=11,
        hiker_id=7,
        name="My Trail",
        destination_name="Lake",
        start_time=datetime(2030, 1, 1, 8, 0, tzinfo=HUT_TIMEZONE),
        expected_arrival=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
    )
    session = FakeSession([
        ExecResult(all=[mine]),
        ExecResult(all=[(11, Point(id=8, name="Lake", predefined=True))]),
    ])

    result = get_my_hikes(session, SimpleNamespace(id=7))

    assert len(result) == 1
    assert result[0].hiker_id == 7
    assert [point.name for point in result[0].points] == ["Lake"]


def test_get_active_hikes_includes_hiker_details_and_ordered_points():
    active = Hike(
        id=11,
        hiker_id=7,
        name="My Trail",
        destination_name="Lake",
        description="via the lake",
        start_time=datetime(2030, 1, 1, 8, 0, tzinfo=HUT_TIMEZONE),
        expected_arrival=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
    )
    hiker = SimpleNamespace(username="anna.rossi", name="Anna", surname="Rossi")
    session = FakeSession([
        ExecResult(all=[(active, hiker)]),
        ExecResult(all=[
            (11, Point(id=8, name="Viso Mozzo", predefined=False)),
            (11, Point(id=9, name="Lago", predefined=True)),
        ]),
    ])

    result = get_active_hikes(session, SimpleNamespace(id=1))

    assert len(result) == 1
    assert isinstance(result[0], ActiveHikePublic)
    assert result[0].hiker_username == "anna.rossi"
    assert (result[0].hiker_name, result[0].hiker_surname) == ("Anna", "Rossi")
    assert result[0].description == "via the lake"
    assert [point.name for point in result[0].points] == ["Viso Mozzo", "Lago"]


def test_copy_popular_hike_rejects_unknown_or_non_suggested_hike():
    session = FakeSession(objects={99: None})
    data = HikeCopy(
        hike_id=99,
        start_time=datetime(2030, 1, 1, 8, 0, tzinfo=HUT_TIMEZONE),
        expected_arrival=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
    )

    with pytest.raises(HTTPException) as exc:
        copy_popular_hike(data, session, SimpleNamespace(id=7))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Popular hike not found"


def test_copy_popular_hike_creates_hiker_copy_with_same_route():
    popular = Hike(
        id=10,
        name="Classic",
        destination_name="Top",
        duration_minutes=180,
        suggested=True,
    )
    session = FakeSession(
        results=[
            ExecResult(first=None),
            ExecResult(all=[(10, Point(id=8, name="Refuge", predefined=True))]),
        ],
        objects={10: popular},
    )
    data = HikeCopy(
        hike_id=10,
        start_time=datetime(2030, 1, 1, 8, 0, tzinfo=HUT_TIMEZONE),
        expected_arrival=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
    )

    result = copy_popular_hike(data, session, SimpleNamespace(id=7))

    assert result.hiker_id == 7
    assert result.name == "Classic"
    assert result.destination_name == "Top"
    assert [point.id for point in result.points] == [8]
