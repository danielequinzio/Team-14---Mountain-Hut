"""
Unit tests of the week copy endpoint (POST /slots/week/copy) in app/routers/slot.py
and of its service in app/services/slot.py.

The functions are called directly with a fake session, so no db and no http are involved.
"""
from contextlib import nullcontext
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException

from app.models import Booking, CopyWeekScheduleRequest, Slot, SlotTable
from app.routers.slot import copy_week_schedule
from app.services.slot import copy_week_schedule as copy_week_schedule_service, slot_start


HUT_TIMEZONE = ZoneInfo("Europe/Rome")
USER = SimpleNamespace(id=5, role="warden")


class FakeSession:
    """Stands in for the db session.

    `results` are the rows of each session.exec call, consumed in order.
    """

    def __init__(self, results=None):
        self.results = list(results or [])
        self.added = []
        self.deleted = []

    def exec(self, query):
        rows = self.results.pop(0)
        return SimpleNamespace(all=lambda: rows, first=lambda: rows[0] if rows else None)

    def add_all(self, objs):
        self.added.extend(objs)

    def delete(self, obj):
        self.deleted.append(obj)

    def flush(self):
        # like the db, the flush gives an id to the new slots: 100, 101, ...
        for index, obj in enumerate(self.added):
            if isinstance(obj, Slot) and obj.id is None:
                obj.id = 100 + index

    def refresh(self, obj):
        obj.id = 1


def make_slot(slot_id, day=1, hour=12):
    start = datetime(2030, 1, day, hour, 0, tzinfo=HUT_TIMEZONE)
    return Slot(id=slot_id, start_time=start, end_time=start.replace(hour=hour + 1), created_by=5)


# Jan 7 2030 is a monday: the source week is Jan 7 - Jan 13, the next one Jan 14 - Jan 20
SOURCE_WEEK = date(2030, 1, 7)
TARGET_WEEK = date(2030, 1, 14)




def at(day, hour):
    return datetime(2030, 1, day, hour, 0, tzinfo=HUT_TIMEZONE)


def copy_week(session, source=SOURCE_WEEK, target=TARGET_WEEK, weeks=1):
    data = CopyWeekScheduleRequest(source_week=source, target_week=target, number_of_weeks=weeks)
    return copy_week_schedule_service(session, data, USER.id)


def added_tables(session):
    return sorted((t.slot_id, t.table_id) for t in session.added if isinstance(t, SlotTable))


def test_copy_week_schedule_copies_slots_and_tables_into_next_week():
    lunch, dinner = make_slot(1, day=7, hour=12), make_slot(2, day=9, hour=19)
    other_week = make_slot(3, day=1)
    tables = [SlotTable(slot_id=1, table_id=4), SlotTable(slot_id=1, table_id=5)]   # dinner has none
    session = FakeSession(results=[[other_week, lunch, dinner], tables])

    # any day of the two weeks works: the copy goes from monday to monday
    result = copy_week(session, source=date(2030, 1, 10), target=date(2030, 1, 16))

    assert [slot_start(s) for s in result] == [at(14, 12), at(16, 19)]
    assert all(s.created_by == USER.id for s in result)
    assert added_tables(session) == [(100, 4), (100, 5)]   # the bookings are not copied
    assert session.deleted == []
    assert session.results == []   # target week empty: no booking check


def test_copy_week_schedule_repeats_over_several_weeks():
    session = FakeSession(results=[[make_slot(1, day=7)], []])

    result = copy_week(session, weeks=3)

    assert [slot_start(s) for s in result] == [at(14, 12), at(21, 12), at(28, 12)]


def test_copy_week_schedule_replaces_target_week_without_bookings():
    source = make_slot(1, day=7, hour=12)
    old = make_slot(2, day=14, hour=12)   # same time as the copy: replaced, not an overlap
    old_table = SlotTable(id=9, slot_id=2, table_id=4)
    session = FakeSession(results=[[source, old], [], [], [old_table]])

    result = copy_week(session)

    assert [slot_start(s) for s in result] == [at(14, 12)]
    assert session.deleted == [old_table, old]   # the tables first, then the slot


def test_copy_week_schedule_rejects_target_week_with_bookings():
    booking = Booking(id=1, user_id=3, slot_id=2, party_size=2)
    session = FakeSession(results=[[make_slot(1, day=7), make_slot(2, day=15)], [booking]])

    with pytest.raises(HTTPException) as exc:
        copy_week(session)

    assert exc.value.status_code == 409
    assert exc.value.detail == "A target week contains bookings and cannot be replaced"
    assert session.added == [] and session.deleted == []


def test_copy_week_schedule_rejects_overlap_with_slot_outside_target_weeks():
    # starts on sunday Jan 20, before the target week, and ends on monday Jan 21 at 13:00
    blocking = Slot(id=2, start_time=at(20, 22), end_time=at(21, 13), created_by=5)
    session = FakeSession(results=[[make_slot(1, day=7, hour=12), blocking]])

    with pytest.raises(HTTPException) as exc:
        copy_week(session, target=date(2030, 1, 21))

    assert exc.value.status_code == 409
    assert exc.value.detail == "The copied schedule overlaps an existing slot"
    assert session.added == []


@pytest.mark.parametrize("weeks_ago", [0, 1], ids=["current-week", "past-week"])
def test_copy_week_schedule_rejects_target_not_in_future(weeks_ago):
    target = datetime.now(HUT_TIMEZONE).date() - timedelta(weeks=weeks_ago)

    with pytest.raises(HTTPException) as exc:
        copy_week(FakeSession(), source=target - timedelta(weeks=1), target=target)

    assert exc.value.status_code == 400
    assert exc.value.detail == "The target week must be in the future"


@pytest.mark.parametrize(
    ("source", "target"),
    [(date(2030, 1, 7), date(2030, 1, 13)), (date(2030, 1, 14), date(2030, 1, 7))],
    ids=["same-week", "earlier-week"],
)
def test_copy_week_schedule_rejects_target_not_after_source(source, target):
    with pytest.raises(HTTPException) as exc:
        copy_week(FakeSession(), source=source, target=target)

    assert exc.value.status_code == 400
    assert exc.value.detail == "The target week must be after the source week"


def test_copy_week_schedule_rejects_empty_source_week():
    session = FakeSession(results=[[make_slot(1, day=14)]])   # only in the target week

    with pytest.raises(HTTPException) as exc:
        copy_week(session)

    assert exc.value.status_code == 400
    assert exc.value.detail == "The source week has no slots"





