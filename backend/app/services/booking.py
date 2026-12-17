from datetime import date, datetime, time, timedelta
from dataclasses import dataclass

from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models import (
    Booking,
    BookingRequirement,
    BookingTable,
    BookingUpdate,
    Slot,
    SlotTable,
    Table,
    User,
)
from app.models.booking import BookingTableReassignment, SlotBooking, SlotBookingTable
from app.models.booking_requirement import BookingRequirementCreate
from app.services.slot import HUT_TIMEZONE, hut_time as _hut_time, slot_end, slot_start

from itertools import combinations


@dataclass(frozen=True)
class TableAvailability:
    number: int
    slot_table: SlotTable
    capacity: int
    free_seats: int


def _slot_datetime(data_date: date, data_time: time) -> datetime:
    return datetime.combine(data_date, data_time, HUT_TIMEZONE)


def ensure_change_allowed(slot: Slot) -> None:
    if datetime.now(HUT_TIMEZONE) > slot_start(slot) - timedelta(hours=48):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Booking changes must be made at least 48 hours before the slot",
        )


def get_user(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user


def find_slot(session: Session, data_date: date, data_time: time) -> Slot:
    requested = _slot_datetime(data_date, data_time)
    slots = session.exec(select(Slot)).all()
    slot = next(
        (candidate for candidate in slots if slot_start(candidate) == requested),
        None,
    )
    if slot is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Slot not available")
    if datetime.now(HUT_TIMEZONE) > slot_start(slot) - timedelta(hours=2):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Bookings are closed less than two hours before the slot",
        )
    return slot


def find_slot_for_staff(session: Session, data_date: date, data_time: time) -> Slot:
    requested = _slot_datetime(data_date, data_time)
    slot = next(
        (
            candidate
            for candidate in session.exec(select(Slot)).all()
            if slot_start(candidate) == requested
        ),
        None,
    )
    if slot is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Slot not available")
    return slot


def booking_response(session: Session, booking: Booking) -> dict:
    assignments = session.exec(
        select(BookingTable, Table.number)
        .join(SlotTable, SlotTable.id == BookingTable.slot_table_id)
        .join(Table, Table.id == SlotTable.table_id)
        .where(BookingTable.booking_id == booking.id)
    ).all()
    slot = session.get(Slot, booking.slot_id)
    if slot is None:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Booking slot not found",
        )
    return {
        "id": booking.id,
        "date": slot_start(slot).date(),
        "time": slot_start(slot).time(),
        "party_size": booking.party_size,
        "tables": [
            {"number": number, "seats": seats.seats_booked}
            for seats, number in assignments
        ],
    }


def allocate(free: dict[int, int], party_size: int) -> list[tuple[int, int]] | None:
    """
    free: {table_number: posti_liberi} per lo slot richiesto
    Ritorna [(table_id, posti_assegnati), ...] oppure None se non c'è posto.
    """
    if party_size <= 0:
        raise ValueError("party_size must be > 0")

    candidates = {t: f for t, f in free.items() if f > 0}
    if sum(candidates.values()) < party_size:
        return None

    # 1) un solo tavolo: best fit
    single = [(f, t) for t, f in candidates.items() if f >= party_size]
    if single:
        _, table_id = min(single)          # meno posti liberi, poi id più basso
        return [(table_id, party_size)]

    # 2) split: minimo numero di tavoli, poi minimo spreco
    tables = sorted(candidates)             # ordine deterministico
    for k in range(2, len(tables) + 1):
        best = None
        for combo in combinations(tables, k):
            total = sum(candidates[t] for t in combo)
            if total < party_size:
                continue
            key = (total - party_size, combo)   # spreco, poi tie-break su id
            if best is None or key < best:
                best = key
        if best is not None:
            return _distribute(best[1], candidates, party_size)
    return None


def _distribute(combo: tuple[int, ...], free: dict[int, int], n: int) -> list[tuple[int, int]]:
    """Riempie prima i tavoli con più posti liberi; l'ultimo prende il resto."""
    result, remaining = [], n
    for t in sorted(combo, key=lambda t: (-free[t], t)):
        take = min(free[t], remaining)
        result.append((t, take))
        remaining -= take
        if remaining == 0:
            break
    return result


def _get_table_availability(session: Session, slot_id: int) -> list[TableAvailability]:
    slot_tables = session.exec(
        select(SlotTable, Table.number, Table.capacity)
        .join(Table, Table.id == SlotTable.table_id)
        .where(SlotTable.slot_id == slot_id)
    ).all()

    return [
        TableAvailability(
            number=number,
            slot_table=slot_table,
            capacity=capacity,
            free_seats=max(capacity - slot_table.occupied_seats, 0),
        )
        for slot_table, number, capacity in slot_tables
    ]


def _allocate_from_availability(
    availability: list[TableAvailability], party_size: int
) -> list[tuple[int, int]] | None:
    return allocate(
        {table.number: table.free_seats for table in availability},
        party_size,
    )


def get_free_seats(session: Session, slot_id: int) -> dict[int, int]:
    """Return free seats by table number from the slot's persisted counters."""
    return {
        table.number: table.free_seats
        for table in _get_table_availability(session, slot_id)
    }


def check_availability(
    session: Session,
    data_date: date,
    data_time: time,
    party_size: int,
) -> dict:
    """Check whether a party can be seated without changing the database."""
    slot = find_slot(session, data_date, data_time)
    availability = _get_table_availability(session, slot.id)
    assignment = _allocate_from_availability(availability, party_size)

    return {
        "available": assignment is not None,
        "tables": [
            {"number": table_number, "seats": seats}
            for table_number, seats in (assignment or [])
        ],
    }


def assign_tables(session: Session, booking: Booking) -> list[BookingTable] | None:
    """Persist the table assignment for an existing booking.

    The booking must already have its ``slot_id`` and ``party_size`` set.  The
    caller owns the transaction; this function only flushes so that the
    generated booking id is available to the assignment rows.
    """
    availability = _get_table_availability(session, booking.slot_id)
    assignment = _allocate_from_availability(availability, booking.party_size)
    if assignment is None:
        return None

    table_by_number = {table.number: table for table in availability}

    for table_number, seats in assignment:
        table = table_by_number[table_number]
        if table.slot_table.occupied_seats + seats > table.capacity:
            return None

    if booking.id is None:
        session.add(booking)
        session.flush()

    rows = []

    for table_number, seats in assignment:
        slot_table = table_by_number[table_number].slot_table
        slot_table.occupied_seats += seats
        rows.append(
            BookingTable(
                booking_id=booking.id,
                slot_table_id=slot_table.id,
                seats_booked=seats,
            )
        )

    session.add_all(rows)
    session.flush()
    return rows


def release_tables(session: Session, booking: Booking) -> None:
    """Release the seats currently assigned to a booking."""
    rows = session.exec(
        select(BookingTable).where(BookingTable.booking_id == booking.id)
    ).all()
    if not rows:
        return
    slot_tables = {
        row.id: row
        for row in session.exec(
            select(SlotTable).where(
                SlotTable.id.in_([assignment.slot_table_id for assignment in rows])
            )
        ).all()
    }
    for row in rows:
        slot_tables[row.slot_table_id].occupied_seats -= row.seats_booked
        session.delete(row)
    session.flush()


def change_booking_for_staff(
    session: Session, booking_id: int, data: BookingUpdate
) -> dict:
    booking = session.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")

    if (data.date is None) != (data.time is None):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Date and time must be changed together",
        )

    new_slot = session.get(Slot, booking.slot_id)
    if new_slot is None:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Booking slot not found",
        )
    if data.date is not None and data.time is not None:
        new_slot = find_slot_for_staff(session, data.date, data.time)

    if new_slot.id != booking.slot_id and session.exec(
        select(Booking).where(
            Booking.user_id == booking.user_id,
            Booking.slot_id == new_slot.id,
            Booking.id != booking.id,
        )
    ).first():
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "A booking already exists for this slot",
        )

    release_tables(session, booking)
    booking.slot_id = new_slot.id
    if data.party_size is not None:
        booking.party_size = data.party_size
    if assign_tables(session, booking) is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "There are not enough seats for this party",
        )

    if data.requirements is not None:
        requirements = session.exec(
            select(BookingRequirement).where(
                BookingRequirement.booking_id == booking.id
            )
        ).all()
        for requirement in requirements:
            session.delete(requirement)
        session.flush()
        session.add_all(
            [
                BookingRequirement(
                    booking_id=booking.id,
                    allergies=requirement.allergies,
                    description=requirement.description,
                )
                for requirement in data.requirements
            ]
        )

    return booking_response(session, booking)


def reassign_booking_table_assignments(
    session: Session,
    booking_id: int,
    data: BookingTableReassignment,
) -> dict:
    booking = session.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")

    requested = {
        assignment.slot_table_id: assignment.seats_booked
        for assignment in data.assignments
    }
    if len(requested) != len(data.assignments):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "A slot table cannot be assigned more than once",
        )
    if sum(requested.values()) != booking.party_size:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Assigned seats must match the booking party size",
        )

    existing = session.exec(
        select(BookingTable).where(BookingTable.booking_id == booking.id)
    ).all()
    existing_seats = {row.slot_table_id: row.seats_booked for row in existing}
    slot_table_ids = set(requested) | set(existing_seats)
    slot_tables = session.exec(
        select(SlotTable, Table.capacity)
        .join(Table, Table.id == SlotTable.table_id)
        .where(SlotTable.id.in_(slot_table_ids))
    ).all()
    table_by_id = {
        slot_table.id: (slot_table, capacity)
        for slot_table, capacity in slot_tables
    }

    if any(slot_table_id not in table_by_id for slot_table_id in requested):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "One or more tables are not assigned to the booking slot",
        )
    if any(slot_table_id not in table_by_id for slot_table_id in existing_seats):
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Existing table assignment is inconsistent",
        )
    if any(
        table_by_id[slot_table_id][0].slot_id != booking.slot_id
        for slot_table_id in requested
    ):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "All tables must belong to the booking slot",
        )
    if any(
        table_by_id[slot_table_id][0].slot_id != booking.slot_id
        for slot_table_id in existing_seats
    ):
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Existing table assignment is inconsistent",
        )

    new_occupancy = {}
    for slot_table_id, (slot_table, capacity) in table_by_id.items():
        old_seats = existing_seats.get(slot_table_id, 0)
        if slot_table.occupied_seats < old_seats:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                "Table occupancy is inconsistent with its booking assignments",
            )
        occupied = slot_table.occupied_seats - old_seats + requested.get(slot_table_id, 0)
        if occupied > capacity:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "There are not enough seats at one or more tables",
            )
        new_occupancy[slot_table_id] = occupied

    for slot_table_id, occupied in new_occupancy.items():
        table_by_id[slot_table_id][0].occupied_seats = occupied
    for assignment in existing:
        session.delete(assignment)
    session.flush()
    session.add_all(
        [
            BookingTable(
                booking_id=booking.id,
                slot_table_id=slot_table_id,
                seats_booked=seats_booked,
            )
            for slot_table_id, seats_booked in requested.items()
        ]
    )
    session.flush()
    return booking_response(session, booking)


def list_slot_bookings(session: Session, slot_id: int) -> list[SlotBooking]:
    """Every booking of the slot, with its hiker, tables and requirements (MH-13)."""
    if session.get(Slot, slot_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")

    bookings = session.exec(
        select(Booking, User)
        .join(User, User.id == Booking.user_id)
        .where(Booking.slot_id == slot_id)
        .order_by(Booking.id)
    ).all()
    result: dict[int, SlotBooking] = {
        booking.id: SlotBooking(
            id=booking.id,
            hiker_id=user.id,
            hiker_name=user.name,
            hiker_surname=user.surname,
            party_size=booking.party_size,
        )
        for booking, user in bookings
    }

    # tables and requirements are fetched separately: a booking may have several of each, or none
    tables = session.exec(
        select(BookingTable.booking_id, SlotTable.id, Table.number, BookingTable.seats_booked)
        .join(SlotTable, SlotTable.id == BookingTable.slot_table_id)
        .join(Table, Table.id == SlotTable.table_id)
        .where(BookingTable.booking_id.in_(list(result)))
        .order_by(Table.number)
    ).all()
    for booking_id, slot_table_id, number, seats in tables:
        result[booking_id].tables.append(
            SlotBookingTable(slot_table_id=slot_table_id, number=number, seats=seats)
        )

    requirements = session.exec(
        select(BookingRequirement)
        .where(BookingRequirement.booking_id.in_(list(result)))
        .order_by(BookingRequirement.id)
    ).all()
    for requirement in requirements:
        result[requirement.booking_id].requirements.append(
            BookingRequirementCreate(
                allergies=requirement.allergies,
                description=requirement.description,
            )
        )

    return list(result.values())