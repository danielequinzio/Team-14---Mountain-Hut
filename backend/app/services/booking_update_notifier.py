"""MH-14 - Receive updates.

When the staff changes a booking through the routes of MH-13, the hiker gets an email
with what changed. The routes are left as they are: this middleware wraps them.

    PATCH /booking/staff/{booking_id}    date/time, party size, requirements
    PATCH /booking/{booking_id}/tables   people moved to other tables

Before the request it saves the state of the booking; after a 200 it compares it with
the new state and, if something changed, sends the email after the response is sent.
A refused change (4xx/5xx) changes nothing in the db, so nothing is sent.
"""

import logging
import re

from sqlmodel import Session
from starlette.background import BackgroundTask, BackgroundTasks
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app import database
from app.services.notification import (
    BookingSnapshot,
    ReservationUpdate,
    booking_snapshot,
    build_update,
    send_booking_update,
)

logger = logging.getLogger(__name__)

# the routes of MH-13 (staff only): the hiker's own PATCH /booking/{id} already sends its email (MH-06)
STAFF_CHANGE_ROUTES = (
    re.compile(r"^/booking/staff/(\d+)/?$"),
    re.compile(r"^/booking/(\d+)/tables/?$"),
)


def staff_change_booking_id(method: str, path: str) -> int | None:
    """The booking id if the request is a staff change of a booking, None otherwise."""
    if method != "PATCH":
        return None
    for route in STAFF_CHANGE_ROUTES:
        match = route.match(path)
        if match:
            return int(match.group(1))
    return None


def _snapshot(booking_id: int) -> BookingSnapshot | None:
    # its own short session: the route's session doesn't exist yet
    with Session(database.engine) as session:
        return booking_snapshot(session, booking_id)


def _update(booking_id: int, before: BookingSnapshot) -> ReservationUpdate | None:
    # a new session: it reads what the route has just committed
    with Session(database.engine) as session:
        return build_update(session, booking_id, before)


class BookingUpdateMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        booking_id = staff_change_booking_id(request.method, request.url.path)
        if booking_id is None:
            return await call_next(request)

        try:
            before = await run_in_threadpool(_snapshot, booking_id)
        except Exception:  # the notification must never stop the change itself
            logger.exception("Booking %s: state before the change not read", booking_id)
            before = None

        response = await call_next(request)
        if response.status_code != 200 or before is None:
            return response

        try:
            update = await run_in_threadpool(_update, booking_id, before)
        except Exception:  # the change is already committed: only log
            logger.exception("Booking %s: update email not prepared", booking_id)
            return response
        if update is not None:
            # sent after the response, like the other emails (BackgroundTasks in the routes)
            # keeps any task already attached to the response
            tasks = BackgroundTasks([response.background] if response.background else [])
            tasks.add_task(send_booking_update, update)
            response.background = tasks
        return response