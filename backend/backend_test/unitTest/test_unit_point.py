from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.models import Point, PointCreate
from app.routers.point import create_custom_point, create_point_of_interest, get_points


class ExecResult:
    def __init__(self, first=None, all=None):
        self._first = first
        self._all = [] if all is None else all

    def first(self):
        return self._first

    def all(self):
        return self._all


class FakeSession:
    def __init__(self, results=None):
        self.results = list(results or [])
        self.added = []
        self.refreshed = []

    def exec(self, query):
        return self.results.pop(0)

    def add(self, item):
        self.added.append(item)

    def commit(self):
        pass

    def rollback(self):
        pass

    def refresh(self, item):
        if getattr(item, "id", None) is None:
            item.id = 100
        self.refreshed.append(item)


def test_create_point_of_interest_saves_predefined_point():
    session = FakeSession([ExecResult(first=None)])
    data = PointCreate(name="  Colle  ")

    result = create_point_of_interest(data, session, SimpleNamespace(id=1))

    assert result.name == "Colle"
    assert result.predefined is True
    assert len(session.added) == 1
    assert isinstance(session.added[0], Point)


def test_create_point_of_interest_rejects_duplicate_case_insensitively():
    session = FakeSession([ExecResult(first=Point(id=3, name="Colle Bourget", predefined=True))])

    with pytest.raises(HTTPException) as exc:
        create_point_of_interest(PointCreate(name="colle bourget"), session, SimpleNamespace(id=1))

    assert exc.value.status_code == 409
    assert exc.value.detail == "A point of interest with this name already exists"


def test_create_custom_point_rejects_predefined_name():
    session = FakeSession([ExecResult(first=Point(id=3, name="Colle Bourget", predefined=True))])

    with pytest.raises(HTTPException) as exc:
        create_custom_point(PointCreate(name="Colle Bourget"), session, SimpleNamespace(id=7))

    assert exc.value.status_code == 409
    assert exc.value.detail == "A point of interest with this name already exists: choose it instead"


def test_create_custom_point_saves_non_predefined_point():
    session = FakeSession([ExecResult(first=None)])

    result = create_custom_point(PointCreate(name="Bivacco mio"), session, SimpleNamespace(id=7))

    assert result.name == "Bivacco mio"
    assert result.predefined is False
    assert isinstance(session.added[0], Point)


def test_get_points_returns_only_predefined_points():
    points = [
        Point(id=1, name="Alpine Hut", predefined=True),
        Point(id=2, name="Mountain Pass", predefined=True),
    ]
    session = FakeSession([ExecResult(all=points)])

    result = get_points(session, SimpleNamespace(id=1))

    assert [point.model_dump() for point in result] == [
        {"id": 1, "name": "Alpine Hut", "predefined": True},
        {"id": 2, "name": "Mountain Pass", "predefined": True},
    ]
