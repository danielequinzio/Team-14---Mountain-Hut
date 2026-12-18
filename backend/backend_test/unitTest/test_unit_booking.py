from contextlib import nullcontext
from datetime import date, datetime, time, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException

from app.models import (
    Booking,
    BookingCreate,
    BookingRequirement,
    BookingTable,
    BookingUpdate,
    CurrentUser,
    Roles,
    Slot,
    SlotTable,
    Table,
    User,
)
from app.routers.booking import (
    create_booking,
    delete_booking,
    get_my_bookings,
    update_booking,
    create_booking_for_hiker,
    update_booking_for_staff as update_staff_booking_route,
    reassign_booking_tables,
    get_bookings_for_slot,
)
import app.services.booking as booking_service  
from app.services.booking import (
    _distribute,
    _slot_datetime,
    allocate,
    assign_tables,
    booking_response,
    check_availability,
    change_booking_for_staff,
    find_slot_for_staff,
    find_slot,
    get_free_seats,
    get_user,
    reassign_booking_table_assignments,
    slot_start,
    list_slot_bookings,
)

from app.services.notification import (
    send_booking_cancellation,
    send_booking_change,
    send_booking_confirmation,
)
from app.models.booking_requirement import BookingRequirementCreate
from app.models.booking import BookingTableAssignment, BookingTableReassignment

HUT_TIMEZONE = ZoneInfo("Europe/Rome")


def test_allocate_prefers_best_fit_single_table():
    assert allocate({1: 8, 2: 5, 3: 6}, 5) == [(2, 5)]


def test_allocate_splits_using_minimum_waste_and_deterministic_order():
    assert allocate({1: 3, 2: 4, 3: 4}, 7) == [(2, 4), (1, 3)]


@pytest.mark.parametrize("party_size", [0, -1])
def test_allocate_rejects_non_positive_party_size(party_size):
    with pytest.raises(ValueError, match="party_size must be > 0"):
        allocate({1: 4}, party_size)


def test_allocate_returns_none_when_capacity_is_insufficient():
    assert allocate({1: 2, 2: 0}, 3) is None


def test_allocate_skips_combinations_that_are_too_small():
    assert allocate({1: 2, 2: 2, 3: 5}, 6) == [(3, 5), (1, 1)]


def test_allocate_uses_three_tables_when_no_pair_is_large_enough():
    assert allocate({1: 2, 2: 2, 3: 2}, 5) == [(1, 2), (2, 2), (3, 1)]


def test_allocate_returns_none_when_no_combination_is_found(monkeypatch):
    # The final `return None` is a defensive fallback: with real input the combination
    # of all tables always fits, so combinations() is stubbed to reach it.
    monkeypatch.setattr(booking_service, "combinations", lambda tables, k: iter(()))

    assert allocate({1: 2, 2: 2}, 3) is None


def test_distribute_fills_largest_tables_first():
    assert _distribute((1, 2), {1: 2, 2: 5}, 4) == [(2, 4)]


def test_distribute_returns_partial_result_when_n_exceeds_capacity():
    assert _distribute((1, 2), {1: 2, 2: 3}, 10) == [(2, 3), (1, 2)]


def test_slot_start_and_slot_datetime_normalize_to_hut_timezone():
    naive = datetime(2030, 1, 1, 12, 0)
    slot = Slot(id=1, start_time=naive, end_time=naive, created_by=1)

    assert slot_start(slot).tzinfo == HUT_TIMEZONE
    assert _slot_datetime(date(2030, 1, 1), time(12, 0)).tzinfo == HUT_TIMEZONE


def test_get_user_returns_user():
    user = CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER)
    session = MagicMock()
    session.get.return_value = user

    assert get_user(session, 3) == user


def test_get_user_raises_when_user_does_not_exist():
    session = MagicMock()
    session.get.return_value = None

    with pytest.raises(HTTPException) as exc:
        get_user(session, 99)

    assert exc.value.status_code == 401


def test_find_slot_returns_matching_future_slot():
    start = datetime.now(HUT_TIMEZONE) + timedelta(hours=4)
    slot = Slot(id=1, start_time=start, end_time=start, created_by=1)
    session = MagicMock()
    session.exec.return_value.all.return_value = [slot]

    assert find_slot(session, start.date(), start.time()) is slot


def test_find_slot_raises_when_slot_is_missing_or_booking_is_closed():
    session = MagicMock()
    session.exec.return_value.all.return_value = []

    with pytest.raises(HTTPException) as missing:
        find_slot(session, date(2030, 1, 1), time(12, 0))
    assert missing.value.status_code == 400

    closed = datetime.now(HUT_TIMEZONE) + timedelta(hours=1)
    session.exec.return_value.all.return_value = [
        Slot(id=1, start_time=closed, end_time=closed, created_by=1)
    ]
    with pytest.raises(HTTPException) as too_late:
        find_slot(session, closed.date(), closed.time())
    assert too_late.value.status_code == 400


def test_booking_response_returns_assigned_tables():
    slot = Slot(
        id=2,
        start_time=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
        end_time=datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE),
        created_by=1,
    )
    assignment = BookingTable(booking_id=8, slot_table_id=10, seats_booked=3)
    session = MagicMock()
    session.exec.return_value.all.return_value = [(assignment, 4)]
    session.get.return_value = slot

    result = booking_response(session, Booking(id=8, user_id=1, slot_id=2, party_size=3))

    assert result["id"] == 8
    assert result["tables"] == [{"number": 4, "seats": 3}]


def test_booking_response_raises_when_slot_is_missing():
    session = MagicMock()
    session.exec.return_value.all.return_value = []
    session.get.return_value = None

    with pytest.raises(HTTPException) as exc:
        booking_response(session, Booking(id=8, user_id=1, slot_id=2, party_size=3))

    assert exc.value.status_code == 500


def test_get_free_seats_returns_persisted_availability(monkeypatch):
    availability = [
        SimpleNamespace(number=1, free_seats=2),
        SimpleNamespace(number=2, free_seats=4),
    ]
    monkeypatch.setattr("app.services.booking._get_table_availability", lambda session, slot_id: availability)

    assert get_free_seats(MagicMock(), 5) == {1: 2, 2: 4}


def test_check_availability_returns_table_distribution_without_booking(monkeypatch):
    session = MagicMock()
    slot = SimpleNamespace(id=5)
    monkeypatch.setattr(booking_service, "find_slot", lambda *args: slot)
    monkeypatch.setattr(
        booking_service,
        "_get_table_availability",
        lambda current_session, slot_id: [
            SimpleNamespace(number=1, free_seats=2),
            SimpleNamespace(number=2, free_seats=3),
            SimpleNamespace(number=3, free_seats=1),
        ],
    )

    result = check_availability(session, date(2030, 1, 1), time(12, 0), 6)

    assert result == {
        "available": True,
        "tables": [
            {"number": 2, "seats": 3},
            {"number": 1, "seats": 2},
            {"number": 3, "seats": 1},
        ],
    }
    session.add.assert_not_called()
    session.add_all.assert_not_called()
    session.flush.assert_not_called()


def test_check_availability_returns_unavailable_without_table_assignments(monkeypatch):
    session = MagicMock()
    monkeypatch.setattr(
        booking_service,
        "find_slot",
        lambda *args: SimpleNamespace(id=5),
    )
    monkeypatch.setattr(
        booking_service,
        "_get_table_availability",
        lambda current_session, slot_id: [
            SimpleNamespace(number=1, free_seats=2),
            SimpleNamespace(number=2, free_seats=3),
        ],
    )

    result = check_availability(session, date(2030, 1, 1), time(12, 0), 6)

    assert result == {"available": False, "tables": []}
    session.add.assert_not_called()
    session.add_all.assert_not_called()
    session.flush.assert_not_called()


def test_get_table_availability_clamps_negative_free_seats():
    slot_table = SlotTable(id=10, slot_id=2, table_id=3, occupied_seats=8)
    session = MagicMock()
    session.exec.return_value.all.return_value = [(slot_table, 4, 6)]

    availability = booking_service._get_table_availability(session, 2)

    assert availability[0].number == 4
    assert availability[0].capacity == 6
    assert availability[0].free_seats == 0


def test_allocate_from_availability_uses_table_numbers():
    availability = [
        booking_service.TableAvailability(
            number=4,
            slot_table=SlotTable(id=10, slot_id=2, table_id=3),
            capacity=6,
            free_seats=4,
        )
    ]

    assert booking_service._allocate_from_availability(availability, 3) == [(4, 3)]


def test_assign_tables_persists_booking_and_assignments():
    slot_table = SlotTable(id=10, slot_id=2, table_id=3, occupied_seats=1)
    availability = [
        SimpleNamespace(
            number=4,
            slot_table=slot_table,
            capacity=6,
            free_seats=5,
        )
    ]
    session = MagicMock()
    session.flush.side_effect = lambda: setattr(booking, "id", 20)
    booking = Booking(user_id=1, slot_id=2, party_size=3)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(
        booking_service,
        "_get_table_availability",
        lambda current_session, slot_id: availability,
    )
    result = assign_tables(session, booking)
    monkeypatch.undo()

    assert booking.id == 20
    assert slot_table.occupied_seats == 4
    assert result[0].seats_booked == 3
    session.add.assert_called_once_with(booking)
    session.add_all.assert_called_once()


def test_assign_tables_returns_none_when_no_assignment_is_possible(monkeypatch):
    monkeypatch.setattr(booking_service, "_get_table_availability", lambda session, slot_id: [])
    session = MagicMock()
    booking = Booking(id=20, user_id=1, slot_id=2, party_size=3)

    assert assign_tables(session, booking) is None
    session.add.assert_not_called()
    session.add_all.assert_not_called()


def test_assign_tables_rejects_assignment_exceeding_capacity(monkeypatch):
    availability = [
        booking_service.TableAvailability(
            number=4,
            slot_table=SlotTable(id=10, slot_id=2, table_id=3, occupied_seats=5),
            capacity=6,
            free_seats=4,
        )
    ]
    monkeypatch.setattr(
        booking_service,
        "_get_table_availability",
        lambda session, slot_id: availability,
    )
    monkeypatch.setattr(
        booking_service,
        "_allocate_from_availability",
        lambda current_availability, party_size: [(4, 2)],
    )
    session = MagicMock()
    booking = Booking(id=20, user_id=1, slot_id=2, party_size=2)

    assert assign_tables(session, booking) is None
    session.add_all.assert_not_called()


def test_assign_tables_uses_existing_booking_id(monkeypatch):
    slot_table = SlotTable(id=10, slot_id=2, table_id=3, occupied_seats=1)
    availability = [
        booking_service.TableAvailability(
            number=4,
            slot_table=slot_table,
            capacity=6,
            free_seats=5,
        )
    ]
    monkeypatch.setattr(
        booking_service,
        "_get_table_availability",
        lambda session, slot_id: availability,
    )
    session = MagicMock()
    booking = Booking(id=20, user_id=1, slot_id=2, party_size=2)

    result = assign_tables(session, booking)

    assert result[0].booking_id == 20
    session.add.assert_not_called()
    session.add_all.assert_called_once()


def test_create_booking_returns_booking_response(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()
    confirmation = MagicMock()  
    session.exec.return_value.first.return_value = None
    user = CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER)
    db_user = SimpleNamespace(id=3)
    slot = SimpleNamespace(id=9)
    response = {"id": 20}
    booking = None

    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: db_user)
    monkeypatch.setattr("app.routers.booking.find_slot", lambda session, data_date, data_time: slot)
    monkeypatch.setattr("app.routers.booking.assign_tables", lambda session, value: [MagicMock()])

    def make_response(current_session, value):
        nonlocal booking
        booking = value
        return response

    monkeypatch.setattr("app.routers.booking.booking_response", make_response)

    monkeypatch.setattr("app.routers.booking.build_confirmation",lambda current_user, current_slot, value, requirements: confirmation)

    result = create_booking(
        BookingCreate(date=date(2030, 1, 1), time=time(12, 0), party_size=3),
        session,
        user,
        background_tasks
    )

    assert result == response
    assert booking.user_id == 3
    assert booking.slot_id == 9
    assert booking.party_size == 3
    background_tasks.add_task.assert_called_once_with(send_booking_confirmation, confirmation)


def test_create_booking_persists_all_requirements(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()
    session.exec.return_value.first.return_value = None
    db_user = SimpleNamespace(id=3)
    slot = SimpleNamespace(id=9)
    requirements = [
        {"allergies": True, "description": "1 peanut allergy"},
        {"allergies": False, "description": "2 vegetarians"},
    ]

    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: db_user)
    monkeypatch.setattr("app.routers.booking.find_slot", lambda session, data_date, data_time: slot)

    def assign_tables_and_set_id(current_session, booking):
        booking.id = 20
        return [MagicMock()]

    monkeypatch.setattr("app.routers.booking.assign_tables", assign_tables_and_set_id)
    monkeypatch.setattr("app.routers.booking.booking_response", lambda session, booking: {"id": booking.id})
    monkeypatch.setattr("app.routers.booking.build_confirmation", lambda current_user, current_slot, booking, requirements: MagicMock(),)

    result = create_booking(
        BookingCreate(
            date=date(2030, 1, 1),
            time=time(12, 0),
            party_size=3,
            requirements=requirements,
        ),
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        background_tasks,
    )

    persisted_requirements = session.add_all.call_args.args[0]
    assert result == {"id": 20}
    assert persisted_requirements == [
        BookingRequirement(
            booking_id=20,
            allergies=True,
            description="1 peanut allergy",
        ),
        BookingRequirement(
            booking_id=20,
            allergies=False,
            description="2 vegetarians",
        ),
    ]


def test_create_booking_accepts_no_requirements(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()
    session.exec.return_value.first.return_value = None
    db_user = SimpleNamespace(id=3)
    slot = SimpleNamespace(id=9)

    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: db_user)
    monkeypatch.setattr("app.routers.booking.find_slot", lambda session, data_date, data_time: slot)
    monkeypatch.setattr("app.routers.booking.assign_tables", lambda session, booking: [MagicMock()])
    monkeypatch.setattr("app.routers.booking.booking_response", lambda session, booking: {"id": 20})
    monkeypatch.setattr("app.routers.booking.build_confirmation", lambda current_user, current_slot, booking, requirements: MagicMock(),)

    create_booking(
        BookingCreate(date=date(2030, 1, 1), time=time(12, 0), party_size=3),
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        background_tasks,
    )

    session.add_all.assert_called_once_with([])


def test_create_booking_rejects_duplicate_booking(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()  
    session.exec.return_value.first.return_value = MagicMock()
    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    monkeypatch.setattr("app.routers.booking.find_slot", lambda session, data_date, data_time: SimpleNamespace(id=9))

    with pytest.raises(HTTPException) as exc:
        create_booking(
            BookingCreate(date=date(2030, 1, 1), time=time(12, 0), party_size=3),
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "A booking already exists for this slot"
    background_tasks.add_task.assert_not_called()


def test_create_booking_rejects_when_tables_are_unavailable(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()  
    session.exec.return_value.first.return_value = None
    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    monkeypatch.setattr("app.routers.booking.find_slot", lambda session, data_date, data_time: SimpleNamespace(id=9))
    monkeypatch.setattr("app.routers.booking.assign_tables", lambda session, booking: None)

    with pytest.raises(HTTPException) as exc:
        create_booking(
            BookingCreate(date=date(2030, 1, 1), time=time(12, 0), party_size=3),
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "There are not enough seats for this party"
    background_tasks.add_task.assert_not_called()


def test_create_booking_for_hiker_delegates_to_shared_logic(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()
    hiker = SimpleNamespace(id=12, role=Roles.HIKER)
    data = BookingCreate(date=date(2030, 1, 1), time=time(12, 0), party_size=3)
    expected = {"id": 20}
    session.get.return_value = hiker
    shared_logic = MagicMock(return_value=expected)
    monkeypatch.setattr("app.routers.booking._create_booking_for", shared_logic)

    result = create_booking_for_hiker(12, data, session, MagicMock(), background_tasks)

    assert result == expected
    session.get.assert_called_once_with(User, 12)
    shared_logic.assert_called_once_with(session, hiker, data, background_tasks)


@pytest.mark.parametrize("user", [None, SimpleNamespace(id=12, role=Roles.EMPLOYEE)])
def test_create_booking_for_hiker_rejects_missing_or_non_hiker(user):
    session = MagicMock()
    session.get.return_value = user

    with pytest.raises(HTTPException) as exc:
        create_booking_for_hiker(
            12,
            BookingCreate(date=date(2030, 1, 1), time=time(12, 0), party_size=3),
            session,
            MagicMock(),
            MagicMock(),
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Hiker not found"

def _update_booking_session(
    booking, slot, requirements=(), extra_exec_results=(), requirements_before_extra=True
):
    booking_result = MagicMock()
    booking_result.first.return_value = booking
    requirements_result = MagicMock()
    requirements_result.all.return_value = list(requirements)
    session = MagicMock()
    if requirements_before_extra:
        results = [booking_result, requirements_result, *extra_exec_results]
    else:
        results = [booking_result, *extra_exec_results, requirements_result]
    session.exec.side_effect = results
    session.get.return_value = slot
    return session


def _patch_update_dependencies(monkeypatch, response=None, confirmation=None):
    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.ensure_change_allowed", lambda slot: None)
    monkeypatch.setattr("app.routers.booking.release_tables", MagicMock())
    monkeypatch.setattr("app.routers.booking.assign_tables", lambda session, booking: [MagicMock()])
    monkeypatch.setattr("app.routers.booking.booking_response", lambda session, booking: response or {"id": booking.id})
    monkeypatch.setattr(
        "app.routers.booking.build_confirmation",
        lambda user, slot, booking, requirements: confirmation or MagicMock(),
    )
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=user_id))


def test_update_booking_changes_party_size_and_replaces_requirements(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    slot = SimpleNamespace(id=9)
    new_requirements = [BookingRequirementCreate(allergies=True, description="Nuts")]
    session = _update_booking_session(booking, slot)
    background_tasks = MagicMock()
    _patch_update_dependencies(monkeypatch, response={"id": 20})

    result = update_booking(
        20,
        BookingUpdate(party_size=3, requirements=new_requirements),
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        background_tasks,
    )

    assert result == {"id": 20}
    assert booking.party_size == 3
    assert session.delete.call_count == 0
    persisted = session.add_all.call_args.args[0]
    assert persisted == [
        BookingRequirement(booking_id=20, allergies=True, description="Nuts")
    ]
    background_tasks.add_task.assert_called_once()
    assert background_tasks.add_task.call_args.args[0] is send_booking_change


def test_update_booking_moves_to_new_slot(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    original_slot = SimpleNamespace(id=9)
    new_slot = SimpleNamespace(id=10)
    duplicate_result = MagicMock()
    duplicate_result.first.return_value = None
    session = _update_booking_session(
        booking,
        original_slot,
        extra_exec_results=[duplicate_result],
        requirements_before_extra=False,
    )
    monkeypatch.setattr("app.routers.booking.find_slot", lambda session, date, time: new_slot)
    _patch_update_dependencies(monkeypatch)

    update_booking(
        20,
        BookingUpdate(date=date(2030, 1, 2), time=time(12, 0)),
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        MagicMock(),
    )

    assert booking.slot_id == 10
    assert session.get.called


@pytest.mark.parametrize(
    "payload",
    [BookingUpdate(date=date(2030, 1, 2)), BookingUpdate(time=time(12, 0))],
)
def test_update_booking_requires_date_and_time_together(monkeypatch, payload):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = _update_booking_session(booking, SimpleNamespace(id=9))
    background_tasks = MagicMock()
    _patch_update_dependencies(monkeypatch)

    with pytest.raises(HTTPException) as exc:
        update_booking(
            20,
            payload,
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks,
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Date and time must be changed together"
    background_tasks.add_task.assert_not_called()


def test_update_booking_uses_stored_requirements_for_change_email(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    stored = [BookingRequirement(booking_id=20, allergies=False, description="Vegan")]
    session = _update_booking_session(booking, SimpleNamespace(id=9), stored)
    confirmation = MagicMock()
    background_tasks = MagicMock()
    _patch_update_dependencies(monkeypatch, confirmation=confirmation)

    update_booking(
        20,
        BookingUpdate(party_size=3),
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        background_tasks,
    )

    assert background_tasks.add_task.call_args.args == (send_booking_change, confirmation)


def test_update_booking_rejects_when_tables_are_unavailable(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = _update_booking_session(booking, SimpleNamespace(id=9))
    background_tasks = MagicMock()
    _patch_update_dependencies(monkeypatch)
    monkeypatch.setattr("app.routers.booking.assign_tables", lambda session, booking: None)

    with pytest.raises(HTTPException) as exc:
        update_booking(
            20,
            BookingUpdate(party_size=7),
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks,
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "There are not enough seats for this party"
    assert booking.party_size == 7
    background_tasks.add_task.assert_not_called()


def test_update_booking_rejects_unknown_booking(monkeypatch):
    booking_result = MagicMock()
    booking_result.first.return_value = None
    session = MagicMock()
    session.exec.return_value = booking_result
    background_tasks = MagicMock()
    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=user_id))

    with pytest.raises(HTTPException) as exc:
        update_booking(
            99,
            BookingUpdate(party_size=3),
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Booking not found"
    background_tasks.add_task.assert_not_called()


def _delete_booking_session(booking, requirements=()):
    """Session whose exec() calls return the booking and then its requirements."""
    booking_result = MagicMock()
    booking_result.first.return_value = booking
    requirements_result = MagicMock()
    requirements_result.all.return_value = list(requirements)
    session = MagicMock()
    session.exec.side_effect = [booking_result, requirements_result]
    return session


def _patch_delete_dependencies(monkeypatch):
    release_tables = MagicMock()
    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=user_id))
    monkeypatch.setattr("app.routers.booking.release_tables", release_tables)
    # the fake user has no email/name: the email data is not what these tests check
    monkeypatch.setattr("app.routers.booking.build_confirmation", lambda *args: "cancellation")
    return release_tables


def test_delete_booking_releases_tables_and_deletes_requirements_and_booking(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    requirements = [
        BookingRequirement(id=1, booking_id=20, allergies=True, description="Nuts"),
        BookingRequirement(id=2, booking_id=20, allergies=False, description="Vegan"),
    ]
    session = _delete_booking_session(booking, requirements)
    release_tables = _patch_delete_dependencies(monkeypatch)
    background_tasks = MagicMock()

    result = delete_booking(
        20,
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        background_tasks,
    )

    assert result is None
    release_tables.assert_called_once_with(session, booking)
    deleted = [call.args[0] for call in session.delete.call_args_list]
    # requirements go first, the booking last (FK on booking_id)
    assert deleted == [*requirements, booking]
    background_tasks.add_task.assert_called_once_with(send_booking_cancellation, "cancellation")


def test_delete_booking_without_requirements_deletes_only_booking(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = _delete_booking_session(booking)
    release_tables = _patch_delete_dependencies(monkeypatch)
    background_tasks = MagicMock()

    delete_booking(
        20,
        session,
        CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
        background_tasks,
    )

    release_tables.assert_called_once_with(session, booking)
    session.delete.assert_called_once_with(booking)
    background_tasks.add_task.assert_called_once_with(send_booking_cancellation, "cancellation")


def test_delete_booking_rejects_unknown_or_foreign_booking(monkeypatch):
    # the query filters on user_id too, so another user's booking also yields None
    session = _delete_booking_session(None)
    release_tables = _patch_delete_dependencies(monkeypatch)
    background_tasks = MagicMock()

    with pytest.raises(HTTPException) as exc:
        delete_booking(
            99,
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Booking not found"
    release_tables.assert_not_called()
    session.delete.assert_not_called()
    background_tasks.add_task.assert_not_called()


def test_delete_booking_rejects_booking_without_slot(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = _delete_booking_session(booking)
    session.get.return_value = None
    release_tables = _patch_delete_dependencies(monkeypatch)
    background_tasks = MagicMock()

    with pytest.raises(HTTPException) as exc:
        delete_booking(
            20,
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks,
        )

    assert exc.value.status_code == 500
    assert exc.value.detail == "Booking slot not found"
    release_tables.assert_not_called()
    session.delete.assert_not_called()
    background_tasks.add_task.assert_not_called()


def test_delete_booking_propagates_unknown_user(monkeypatch):
    session = MagicMock()
    background_tasks = MagicMock()

    def missing_user(session, user_id):
        raise HTTPException(404, "User not found")

    monkeypatch.setattr("app.routers.booking.booking_transaction", lambda session: nullcontext())
    monkeypatch.setattr("app.routers.booking.get_user", missing_user)

    with pytest.raises(HTTPException) as exc:
        delete_booking(
            20,
            session,
            CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER),
            background_tasks,
        )

    assert exc.value.status_code == 404
    session.exec.assert_not_called()
    session.delete.assert_not_called()
    background_tasks.add_task.assert_not_called()


def _mock_get_session(booking_rows, requirement_rows):
    """Session whose two exec() calls return the bookings rows and then the requirements."""
    bookings_result = MagicMock()
    bookings_result.all.return_value = booking_rows
    requirements_result = MagicMock()
    requirements_result.all.return_value = requirement_rows
    session = MagicMock()
    session.exec.side_effect = [bookings_result, requirements_result]
    return session


def test_get_my_bookings_returns_empty_list_without_bookings(monkeypatch):
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    session = _mock_get_session([], [])

    result = get_my_bookings(session, CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER))

    assert result == []
    assert session.exec.call_count == 2


def test_get_my_bookings_returns_booking_details(monkeypatch):
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    start = datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE)
    end = datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE)
    session = _mock_get_session([(10, 3, start, end, 2, 3)], [])

    [booking] = get_my_bookings(session, CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER))

    assert booking.id == 10
    assert booking.party_size == 3
    assert booking.slot_time_start == time(12, 0)
    assert booking.slot_time_end == time(13, 30)
    assert [(table.number, table.seats) for table in booking.tables] == [(2, 3)]
    assert booking.requirements == []


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (
            datetime(2030, 1, 1, 11, 0, tzinfo=timezone.utc),
            datetime(2030, 1, 1, 12, 30, tzinfo=timezone.utc),
        ),
        (datetime(2030, 1, 1, 12, 0), datetime(2030, 1, 1, 13, 30)),
    ],
    ids=["utc-from-db", "naive-from-db"],
)
def test_get_my_bookings_returns_slot_times_in_hut_timezone(monkeypatch, start, end):
    # the db may give the slot back in UTC or without timezone: the hiker sees the hut time
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    session = _mock_get_session([(10, 3, start, end, 2, 3)], [])

    [booking] = get_my_bookings(session, CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER))

    assert booking.slot_time_start == time(12, 0)
    assert booking.slot_time_end == time(13, 30)


def test_get_my_bookings_groups_the_tables_of_a_booking(monkeypatch):
    # a party of 10 split over two tables: two rows, one booking
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    start = datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE)
    end = datetime(2030, 1, 1, 15, 0, tzinfo=HUT_TIMEZONE)
    session = _mock_get_session([(11, 10, start, end, 5, 8), (11, 10, start, end, 7, 2)], [])

    result = get_my_bookings(session, CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER))

    assert len(result) == 1
    assert [(table.number, table.seats) for table in result[0].tables] == [(5, 8), (7, 2)]


def test_get_my_bookings_returns_every_booking_with_its_requirements(monkeypatch):
    monkeypatch.setattr("app.routers.booking.get_user", lambda session, user_id: SimpleNamespace(id=3))
    lunch = datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE)
    dinner = datetime(2030, 1, 1, 19, 0, tzinfo=HUT_TIMEZONE)
    rows = [
        (11, 10, lunch, lunch + timedelta(minutes=90), 5, 8),
        (11, 10, lunch, lunch + timedelta(minutes=90), 7, 2),
        (12, 2, dinner, dinner + timedelta(minutes=90), 6, 2),
    ]
    requirements = [
        BookingRequirement(id=1, booking_id=11, allergies=True, description="Gluten free"),
        BookingRequirement(id=2, booking_id=11, allergies=False, description="High chair"),
    ]
    session = _mock_get_session(rows, requirements)

    bookings = get_my_bookings(session, CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER))
    result = {booking.id: booking for booking in bookings}

    assert set(result) == {11, 12}
    # not repeated once per table, even if booking 11 uses two tables
    assert [(r.allergies, r.description) for r in result[11].requirements] == [
        (True, "Gluten free"),
        (False, "High chair"),
    ]
    assert result[12].requirements == []


def test_get_my_bookings_rejects_unknown_user(monkeypatch):
    def missing_user(session, user_id):
        raise HTTPException(401, "User not found")

    monkeypatch.setattr("app.routers.booking.get_user", missing_user)
    session = MagicMock()

    with pytest.raises(HTTPException) as exc:
        get_my_bookings(session, CurrentUser(id=3, username="anna.rossi", role=Roles.HIKER))

    assert exc.value.status_code == 401
    assert exc.value.detail == "User not found"
    session.exec.assert_not_called()


def test_find_slot_for_staff_accepts_slots_within_two_hours():
    start = datetime.now(HUT_TIMEZONE) + timedelta(minutes=45)
    slot = Slot(id=1, start_time=start, end_time=start, created_by=1)
    session = MagicMock()
    session.exec.return_value.all.return_value = [slot]

    assert find_slot_for_staff(session, start.date(), start.time()) is slot


def test_find_slot_for_staff_raises_when_slot_is_missing():
    session = MagicMock()
    session.exec.return_value.all.return_value = []

    with pytest.raises(HTTPException) as exc:
        find_slot_for_staff(session, date(2030, 1, 1), time(12, 0))

    assert exc.value.status_code == 400
    assert exc.value.detail == "Slot not available"


@pytest.mark.parametrize(
    "payload",
    [BookingUpdate(date=date(2030, 1, 2)), BookingUpdate(time=time(12, 0))],
)
def test_change_booking_for_staff_requires_date_and_time_together(payload):
    session = MagicMock()
    session.get.return_value = Booking(id=20, user_id=3, slot_id=9, party_size=2)

    with pytest.raises(HTTPException) as exc:
        change_booking_for_staff(session, 20, payload)

    assert exc.value.status_code == 400
    assert exc.value.detail == "Date and time must be changed together"
    session.get.assert_called_once_with(Booking, 20)
    session.exec.assert_not_called()


def test_change_booking_for_staff_rejects_missing_booking():
    session = MagicMock()
    session.get.return_value = None

    with pytest.raises(HTTPException) as exc:
        change_booking_for_staff(session, 99, BookingUpdate(party_size=3))

    assert exc.value.status_code == 404
    assert exc.value.detail == "Booking not found"
    session.get.assert_called_once_with(Booking, 99)


def test_change_booking_for_staff_rejects_booking_without_slot():
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = MagicMock()
    session.get.side_effect = [booking, None]

    with pytest.raises(HTTPException) as exc:
        change_booking_for_staff(session, 20, BookingUpdate(party_size=3))

    assert exc.value.status_code == 500
    assert exc.value.detail == "Booking slot not found"


def test_change_booking_for_staff_replaces_requirements_and_moves_slot(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    old_slot = SimpleNamespace(id=9)
    new_slot = SimpleNamespace(id=10)
    old_requirement = BookingRequirement(
        id=1, booking_id=20, allergies=False, description="Vegetarian"
    )
    duplicate_result = MagicMock()
    duplicate_result.first.return_value = None
    requirements_result = MagicMock()
    requirements_result.all.return_value = [old_requirement]
    session = MagicMock()
    session.get.side_effect = [booking, old_slot]
    session.exec.side_effect = [duplicate_result, requirements_result]
    monkeypatch.setattr(booking_service, "find_slot_for_staff", lambda *args: new_slot)
    release_tables = MagicMock()
    assign_tables = MagicMock(return_value=[MagicMock()])
    response = {"id": 20, "party_size": 3}
    monkeypatch.setattr(booking_service, "release_tables", release_tables)
    monkeypatch.setattr(booking_service, "assign_tables", assign_tables)
    monkeypatch.setattr(booking_service, "booking_response", lambda *args: response)
    data = BookingUpdate(
        date=date(2030, 1, 2),
        time=time(12, 0),
        requirements=[BookingRequirementCreate(allergies=True, description="Nuts")],
    )

    result = change_booking_for_staff(session, 20, data)

    assert result == response
    assert booking.slot_id == 10
    assert booking.party_size == 2
    release_tables.assert_called_once_with(session, booking)
    assign_tables.assert_called_once_with(session, booking)
    session.delete.assert_called_once_with(old_requirement)
    session.add_all.assert_called_once_with(
        [BookingRequirement(booking_id=20, allergies=True, description="Nuts")]
    )


def test_change_booking_for_staff_keeps_requirements_when_omitted(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    slot = SimpleNamespace(id=9)
    session = MagicMock()
    session.get.side_effect = [booking, slot]
    monkeypatch.setattr(booking_service, "release_tables", MagicMock())
    monkeypatch.setattr(
        booking_service, "assign_tables", MagicMock(return_value=[MagicMock()])
    )
    monkeypatch.setattr(
        booking_service, "booking_response", lambda *args: {"id": 20}
    )

    result = change_booking_for_staff(session, 20, BookingUpdate(party_size=3))

    assert result == {"id": 20}
    assert booking.party_size == 3
    session.exec.assert_not_called()
    session.delete.assert_not_called()
    session.add_all.assert_not_called()


def test_change_booking_for_staff_rejects_duplicate_target_slot(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    old_slot = SimpleNamespace(id=9)
    new_slot = SimpleNamespace(id=10)
    duplicate_result = MagicMock()
    duplicate_result.first.return_value = Booking(
        id=21, user_id=3, slot_id=10, party_size=2
    )
    session = MagicMock()
    session.get.side_effect = [booking, old_slot]
    session.exec.return_value = duplicate_result
    release_tables = MagicMock()
    monkeypatch.setattr(booking_service, "find_slot_for_staff", lambda *args: new_slot)
    monkeypatch.setattr(booking_service, "release_tables", release_tables)

    with pytest.raises(HTTPException) as exc:
        change_booking_for_staff(
            session,
            20,
            BookingUpdate(date=date(2030, 1, 2), time=time(12, 0)),
        )

    assert exc.value.status_code == 409
    assert exc.value.detail == "A booking already exists for this slot"
    release_tables.assert_not_called()


def test_change_booking_for_staff_rejects_insufficient_seats(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    slot = SimpleNamespace(id=9)
    session = MagicMock()
    session.get.side_effect = [booking, slot]
    release_tables = MagicMock()
    monkeypatch.setattr(booking_service, "release_tables", release_tables)
    monkeypatch.setattr(booking_service, "assign_tables", lambda *args: None)

    with pytest.raises(HTTPException) as exc:
        change_booking_for_staff(session, 20, BookingUpdate(party_size=7))

    assert exc.value.status_code == 409
    assert exc.value.detail == "There are not enough seats for this party"
    release_tables.assert_called_once_with(session, booking)


def test_staff_booking_route_delegates_to_service(monkeypatch):
    session = MagicMock()
    data = BookingUpdate(party_size=3)
    expected = {"id": 20}
    transaction = MagicMock(return_value=nullcontext())
    service = MagicMock(return_value=expected)
    monkeypatch.setattr("app.routers.booking.booking_transaction", transaction)
    monkeypatch.setattr("app.routers.booking.change_booking_for_staff", service)

    result = update_staff_booking_route(20, data, session, MagicMock())

    assert result == expected
    transaction.assert_called_once_with(session)
    service.assert_called_once_with(session, 20, data)


def _reassignment_session(booking, existing=(), slot_tables=()):
    session = MagicMock()
    session.get.return_value = booking
    session.exec.side_effect = [
        SimpleNamespace(all=lambda: list(existing)),
        SimpleNamespace(all=lambda: list(slot_tables)),
    ]
    return session


def test_reassign_booking_tables_updates_rows_and_occupancy(monkeypatch):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=4)
    original = BookingTable(
        id=1, booking_id=20, slot_table_id=101, seats_booked=4
    )
    old_table = SlotTable(
        id=101, slot_id=9, table_id=1, occupied_seats=4
    )
    target_table = SlotTable(
        id=102, slot_id=9, table_id=2, occupied_seats=1
    )
    session = _reassignment_session(
        booking,
        existing=[original],
        slot_tables=[(old_table, 4), (target_table, 4)],
    )
    response = {"id": 20, "party_size": 4}
    booking_response = MagicMock(return_value=response)
    monkeypatch.setattr(booking_service, "booking_response", booking_response)
    data = BookingTableReassignment(
        assignments=[
            BookingTableAssignment(slot_table_id=101, seats_booked=2),
            BookingTableAssignment(slot_table_id=102, seats_booked=2),
        ]
    )

    result = reassign_booking_table_assignments(session, 20, data)

    assert result == response
    assert old_table.occupied_seats == 2
    assert target_table.occupied_seats == 3
    session.delete.assert_called_once_with(original)
    [new_assignment, second_assignment] = session.add_all.call_args.args[0]
    assert {
        row.slot_table_id: row.seats_booked
        for row in (new_assignment, second_assignment)
    } == {101: 2, 102: 2}
    assert all(row.booking_id == booking.id for row in (new_assignment, second_assignment))
    booking_response.assert_called_once_with(session, booking)


def test_reassign_booking_tables_rejects_missing_booking():
    session = _reassignment_session(None)
    data = BookingTableReassignment(
        assignments=[BookingTableAssignment(slot_table_id=101, seats_booked=2)]
    )

    with pytest.raises(HTTPException) as exc:
        reassign_booking_table_assignments(session, 20, data)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Booking not found"
    session.exec.assert_not_called()


@pytest.mark.parametrize(
    ("assignments", "detail"),
    [
        (
            [
                BookingTableAssignment(slot_table_id=101, seats_booked=1),
                BookingTableAssignment(slot_table_id=101, seats_booked=1),
            ],
            "A slot table cannot be assigned more than once",
        ),
        (
            [BookingTableAssignment(slot_table_id=101, seats_booked=1)],
            "Assigned seats must match the booking party size",
        ),
    ],
)
def test_reassign_booking_tables_rejects_invalid_assignment_totals(assignments, detail):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = _reassignment_session(booking)

    with pytest.raises(HTTPException) as exc:
        reassign_booking_table_assignments(
            session,
            20,
            BookingTableReassignment(assignments=assignments),
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == detail
    session.exec.assert_not_called()
    session.delete.assert_not_called()


@pytest.mark.parametrize(
    ("slot_table_rows", "status_code", "detail"),
    [
        ([], 400, "One or more tables are not assigned to the booking slot"),
        (
            [(SlotTable(id=101, slot_id=10, table_id=1, occupied_seats=0), 4)],
            400,
            "All tables must belong to the booking slot",
        ),
    ],
)
def test_reassign_booking_tables_rejects_table_outside_booking_slot(
    slot_table_rows, status_code, detail
):
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    session = _reassignment_session(booking, slot_tables=slot_table_rows)
    data = BookingTableReassignment(
        assignments=[BookingTableAssignment(slot_table_id=101, seats_booked=2)]
    )

    with pytest.raises(HTTPException) as exc:
        reassign_booking_table_assignments(session, 20, data)

    assert exc.value.status_code == status_code
    assert exc.value.detail == detail
    session.delete.assert_not_called()
    session.add_all.assert_not_called()


def test_reassign_booking_tables_rejects_insufficient_table_capacity():
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    slot_table = SlotTable(id=101, slot_id=9, table_id=1, occupied_seats=2)
    session = _reassignment_session(booking, slot_tables=[(slot_table, 3)])
    data = BookingTableReassignment(
        assignments=[BookingTableAssignment(slot_table_id=101, seats_booked=2)]
    )

    with pytest.raises(HTTPException) as exc:
        reassign_booking_table_assignments(session, 20, data)

    assert exc.value.status_code == 409
    assert exc.value.detail == "There are not enough seats at one or more tables"
    assert slot_table.occupied_seats == 2
    session.delete.assert_not_called()
    session.add_all.assert_not_called()


def test_reassign_booking_tables_rejects_inconsistent_existing_occupancy():
    booking = Booking(id=20, user_id=3, slot_id=9, party_size=2)
    existing = BookingTable(
        id=1, booking_id=20, slot_table_id=101, seats_booked=2
    )
    slot_table = SlotTable(id=101, slot_id=9, table_id=1, occupied_seats=1)
    session = _reassignment_session(
        booking,
        existing=[existing],
        slot_tables=[(slot_table, 4)],
    )
    data = BookingTableReassignment(
        assignments=[BookingTableAssignment(slot_table_id=101, seats_booked=2)]
    )

    with pytest.raises(HTTPException) as exc:
        reassign_booking_table_assignments(session, 20, data)

    assert exc.value.status_code == 500
    assert exc.value.detail == "Table occupancy is inconsistent with its booking assignments"
    session.delete.assert_not_called()
    session.add_all.assert_not_called()


def test_reassign_booking_tables_route_delegates_inside_transaction(monkeypatch):
    session = MagicMock()
    employee = MagicMock()
    data = BookingTableReassignment(
        assignments=[BookingTableAssignment(slot_table_id=101, seats_booked=2)]
    )
    expected = {"id": 20}
    transaction = MagicMock(return_value=nullcontext())
    service = MagicMock(return_value=expected)
    monkeypatch.setattr("app.routers.booking.booking_transaction", transaction)
    monkeypatch.setattr(
        "app.routers.booking.reassign_booking_table_assignments",
        service,
    )

    result = reassign_booking_tables(20, data, session, employee)

    assert result == expected
    transaction.assert_called_once_with(session)
    service.assert_called_once_with(session, 20, data)


def _slot_bookings_session(bookings, tables, requirements):
    """Session with the slot, whose three exec() calls return bookings, tables and requirements."""
    session = MagicMock()
    session.get.return_value = SimpleNamespace(id=9)
    session.exec.side_effect = [
        SimpleNamespace(all=lambda: bookings),
        SimpleNamespace(all=lambda: tables),
        SimpleNamespace(all=lambda: requirements),
    ]
    return session



def test_list_slot_bookings_rejects_unknown_slot():
    session = MagicMock()
    session.get.return_value = None


    with pytest.raises(HTTPException) as exc:
        list_slot_bookings(session, 99)


    assert exc.value.status_code == 404
    assert exc.value.detail == "Slot not found"
    session.get.assert_called_once_with(Slot, 99)
    session.exec.assert_not_called()



def test_list_slot_bookings_groups_tables_and_requirements_by_booking():
    anna = User(id=3, username="anna.rossi", name="Anna", surname="Rossi")
    paolo = User(id=4, username="paolo.bianchi", name="Paolo", surname="Bianchi")
    bookings = [
        (Booking(id=11, user_id=3, slot_id=9, party_size=10), anna),
        (Booking(id=12, user_id=4, slot_id=9, party_size=2), paolo),    # no tables yet
    ]
    tables = [(11, 101, 5, 8), (11, 102, 7, 2)]     # party of 10 split over two tables
    requirements = [BookingRequirement(id=1, booking_id=12, allergies=True, description="Nuts")]
    session = _slot_bookings_session(bookings, tables, requirements)


    result = {booking.id: booking for booking in list_slot_bookings(session, 9)}


    assert (result[11].hiker_id, result[11].hiker_name, result[11].hiker_surname) == (3, "Anna", "Rossi")
    assert result[11].party_size == 10
    assert [(t.slot_table_id, t.number, t.seats) for t in result[11].tables] == [(101, 5, 8), (102, 7, 2)]
    assert result[11].requirements == []
    assert result[12].tables == []
    assert [(r.allergies, r.description) for r in result[12].requirements] == [(True, "Nuts")]



def test_bookings_for_slot_route_delegates_to_service(monkeypatch):
    session = MagicMock()
    expected = [MagicMock()]
    service = MagicMock(return_value=expected)
    monkeypatch.setattr("app.routers.booking.list_slot_bookings", service)


    result = get_bookings_for_slot(9, session, MagicMock())


    assert result == expected
    service.assert_called_once_with(session, 9)
