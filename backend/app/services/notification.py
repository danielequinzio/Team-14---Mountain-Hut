import logging
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime
from email.message import EmailMessage
from urllib.parse import urlencode
from sqlmodel import Session, select

from app.config import (
    EMAIL_FROM,
    FRONTEND_URL,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USERNAME,
)
from app.models import (
    Booking,
    BookingRequirement,
    BookingRequirementCreate,
    BookingTable,
    ResetData,
    Slot,
    SlotTable,
    Table,
    User,
)
from app.models.hike import HUT_TIMEZONE
from app.services.booking import slot_end, slot_start
from app.services.email_template import (
    render_account_html,
    render_cancellation_html,
    render_change_html,
    render_hiker_returned_html,
    render_html,
    render_overdue_hike_html,
    render_password_reset_html,
    render_update_html,  # MH-14
)

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 10


def _tls_context() -> ssl.SSLContext:
    # TD: explicit verification of the SMTP server certificate and hostname (Sonar python:S4830)
    context = ssl.create_default_context()
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


def _send(message: EmailMessage) -> None:
    # apre la connessione SMTP e invia; le eccezioni le gestisce chi chiama
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS) as smtp:
        if SMTP_USERNAME:  # a real provider; a local Mailpit needs neither TLS nor login
            smtp.starttls(context=_tls_context())
            smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
        smtp.send_message(message)


@dataclass(frozen=True)
class BookingConfirmation:
    # plain data, so the background task doesn't depend on the request's db session
    recipient: str | None  # None for a guest without an email: nothing is sent
    hiker_name: str
    reference: str
    start: datetime
    end: datetime
    party_size: int
    requirements: str | None = None


def booking_reference(booking_id: int) -> str:
    return f"BK-{booking_id:06d}"


def format_requirements(requirements: list[BookingRequirementCreate]) -> str | None:
    """MH-05: one line per requirement of the party, allergies marked; None when there are none."""
    lines = []
    for requirement in requirements:
        description = (requirement.description or "").strip()
        if requirement.allergies:
            lines.append(f"- [Allergy] {description}".rstrip())
        elif description:  # a requirement with no allergy and no text says nothing
            lines.append(f"- {description}")
    return "\n".join(lines) or None


def build_confirmation(
    user: User,
    slot: Slot,
    booking: Booking,
    requirements: list[BookingRequirementCreate] | None = None,   # the requirements stored by MH-05
) -> BookingConfirmation:
    return BookingConfirmation(
        recipient=user.email,
        hiker_name=f"{user.name} {user.surname}",
        reference=booking_reference(booking.id),
        start=slot_start(slot),
        end=slot_end(slot),
        party_size=booking.party_size,
        requirements=format_requirements(requirements or []),
    )


def compose_email(confirmation: BookingConfirmation) -> EmailMessage:
    lines = [
        f"Hello {confirmation.hiker_name},",
        "",
        "your booking at the mountain hut is confirmed.",
        "",
        f"Booking reference: {confirmation.reference}",
        f"Date: {confirmation.start:%d/%m/%Y}",
        f"Time slot: {confirmation.start:%H:%M} - {confirmation.end:%H:%M}",
        f"Party size: {confirmation.party_size}",
    ]
    if confirmation.requirements:
        lines.append(f"Party requirements: {confirmation.requirements}")

    message = EmailMessage()
    message["Subject"] = f"Booking confirmation {confirmation.reference}"
    message["From"] = EMAIL_FROM
    message["To"] = confirmation.recipient
    message.set_content("\n".join(lines))
    return message


def send_booking_confirmation(confirmation: BookingConfirmation) -> None:
    # runs after the booking is committed: a failure here must not undo it, so it is only logged
    if not confirmation.recipient:  # a guest without an email: there is no one to write to
        logger.info("No email address: confirmation %s not sent", confirmation.reference)
        return
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: confirmation %s not sent", confirmation.reference)
        return

    try:
        message = compose_email(confirmation)
        try:
            message.add_alternative(render_html(confirmation), subtype="html")
        except Exception:  # the design must never stop the plain-text email from being sent
            logger.exception("HTML version of %s not built: sending plain text only", confirmation.reference)
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Confirmation %s not sent", confirmation.reference)


def send_pwd_reset(recipient: str, reset: ResetData) -> None:
    # runs after the reset row is committed: a failure here is only logged
    # never log the token itself: anyone reading the logs could reset the password
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: password reset email not sent")
        return

    # the page reads the token from the url and sends it to the backend in the request body
    link = f"{FRONTEND_URL}/reset-password?{urlencode({'token': reset.token})}"

    try:
        message = EmailMessage()
        message["Subject"] = "Password reset"
        message["From"] = EMAIL_FROM
        message["To"] = recipient
        message.set_content(
            "\n".join([
                "Hello,",
                "",
                "open this link to reset your password:",
                "",
                link,
                "",
                f"It expires at {reset.expire_at:%d/%m/%Y %H:%M} UTC.",
                "If you didn't ask for a reset, ignore this email.",
            ])
        )
        message.add_alternative(
            render_password_reset_html(link, reset.expire_at),
            subtype="html",
        )
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS) as smtp:
            if SMTP_USERNAME:  # a real provider; a local Mailpit needs neither TLS nor login
                smtp.starttls(context=_tls_context())
                smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Password reset email not sent")


@dataclass(frozen=True)
class AccountCreated:
    # plain data, so the background task doesn't depend on the request's db session
    recipient: str
    name: str
    surname: str
    username: str
    mobile_number: str
    password: str  # the plain temporary password: only ever goes in the email, never in the logs


def build_account_created(user: User, password: str) -> AccountCreated:
    return AccountCreated(
        recipient=user.email,
        name=user.name,
        surname=user.surname,
        username=user.username,
        mobile_number=user.mobile_number,
        password=password,
    )


def login_url() -> str:
    return f"{FRONTEND_URL}/login"


def compose_account_email(account: AccountCreated) -> EmailMessage:
    lines = [
        f"Hello {account.name} {account.surname},",
        "",
        "an account at the mountain hut has been created for you.",
        "",
        f"Name: {account.name} {account.surname}",
        f"Username: {account.username}",
        f"Email: {account.recipient}",
        f"Mobile number: {account.mobile_number}",
        f"Password: {account.password}",
        "",
        "This password is temporary: please change it as soon as you log in.",
        "",
        f"Log in here: {login_url()}",
    ]

    message = EmailMessage()
    message["Subject"] = "Your Mountain Hut account"
    message["From"] = EMAIL_FROM
    message["To"] = account.recipient
    message.set_content("\n".join(lines))
    return message


def send_account_created(account: AccountCreated) -> None:
    # runs after the user is committed: a failure here must not undo it, so it is only logged
    # never log the password: anyone reading the logs could log in as the hiker
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: account email not sent")
        return

    try:
        message = compose_account_email(account)
        try:
            message.add_alternative(render_account_html(account, login_url()), subtype="html")
        except Exception:  # the design must never stop the plain-text email from being sent
            logger.exception("HTML version of the account email not built: sending plain text only")
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Account email not sent")


# ---------- MH-06: email for a changed booking ----------

def compose_change_email(change: BookingConfirmation) -> EmailMessage:
    lines = [
        f"Hello {change.hiker_name},",
        "",
        "your booking at the mountain hut has been changed. These are the new details:",
        "",
        f"Booking reference: {change.reference}",
        f"Date: {change.start:%d/%m/%Y}",
        f"Time slot: {change.start:%H:%M} - {change.end:%H:%M}",
        f"Party size: {change.party_size}",
    ]
    if change.requirements:
        lines.append(f"Party requirements: {change.requirements}")

    message = EmailMessage()
    message["Subject"] = f"Booking changed {change.reference}"
    message["From"] = EMAIL_FROM
    message["To"] = change.recipient
    message.set_content("\n".join(lines))
    return message


def send_booking_change(change: BookingConfirmation) -> None:
    # runs after the change is committed: a failure here must not undo it, so it is only logged
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: change email %s not sent", change.reference)
        return

    try:
        message = compose_change_email(change)
        try:
            message.add_alternative(render_change_html(change), subtype="html")
        except Exception:  # the design must never stop the plain-text email from being sent
            logger.exception("HTML version of change %s not built: sending plain text only",
                             change.reference)
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):
        logger.exception("Change email %s not sent", change.reference)


# ---------- MH-08: email for a cancelled booking ----------

def compose_cancellation_email(cancellation: BookingConfirmation) -> EmailMessage:
    lines = [
        f"Hello {cancellation.hiker_name},",
        "",
        "your booking at the mountain hut has been cancelled. These are the details of the cancelled booking:",
        "",
        f"Booking reference: {cancellation.reference}",
        f"Date: {cancellation.start:%d/%m/%Y}",
        f"Time slot: {cancellation.start:%H:%M} - {cancellation.end:%H:%M}",
        f"Party size: {cancellation.party_size}",
    ]
    if cancellation.requirements:
        lines.append(f"Party requirements: {cancellation.requirements}")
    lines += [
        "",
        "If you didn't cancel this booking, please contact the hut.",
    ]
    message = EmailMessage()
    message["Subject"] = f"Booking cancelled {cancellation.reference}"
    message["From"] = EMAIL_FROM
    message["To"] = cancellation.recipient
    message.set_content("\n".join(lines))
    return message
        
        
def send_booking_cancellation(cancellation: BookingConfirmation) -> None:
    # runs after the cancellation is committed: a failure here must not undo it, so it is only logged
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: cancellation email %s not sent", cancellation.reference)
        return
    try:
        message = compose_cancellation_email(cancellation)
        try:
            message.add_alternative(render_cancellation_html(cancellation), subtype="html")
        except Exception:  # the design must never stop the plain-text email from being sent
            logger.exception("HTML version of cancellation %s not built: sending plain text only",
                             cancellation.reference)
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Cancellation email %s not sent", cancellation.reference)


# ---------- MH-14: email to the hiker when the staff changes the booking ----------

@dataclass(frozen=True)
class BookingSnapshot:
    # plain data: the state of a booking before or after the staff changed it
    start: datetime
    end: datetime
    party_size: int
    tables: tuple[tuple[int, int], ...]  # (table number, seats), sorted by table number
    requirements: str | None


@dataclass(frozen=True)
class ReservationUpdate:
    # plain data, so the background task doesn't depend on the request's db session
    recipient: str | None  # None for a guest without an email: nothing is sent
    hiker_name: str
    reference: str
    current: BookingSnapshot
    changes: tuple[str, ...]  # one line per changed field


def booking_snapshot(session: Session, booking_id: int) -> BookingSnapshot | None:
    """State of the booking now; None if it doesn't exist (the route then answers 404)."""
    booking = session.get(Booking, booking_id)
    if booking is None:
        return None
    slot = session.get(Slot, booking.slot_id)
    if slot is None:
        return None
    tables = session.exec(
        select(Table.number, BookingTable.seats_booked)
        .join(SlotTable, SlotTable.id == BookingTable.slot_table_id)
        .join(Table, Table.id == SlotTable.table_id)
        .where(BookingTable.booking_id == booking.id)
    ).all()
    requirements = session.exec(
        select(BookingRequirement).where(BookingRequirement.booking_id == booking.id)
    ).all()
    return BookingSnapshot(
        start=slot_start(slot),
        end=slot_end(slot),
        party_size=booking.party_size,
        tables=tuple(sorted((number, seats) for number, seats in tables)),
        requirements=format_requirements(
            [
                BookingRequirementCreate(allergies=r.allergies, description=r.description)
                for r in requirements
            ]
        ),
    )


def format_tables(tables: tuple[tuple[int, int], ...]) -> str:
    if not tables:
        return "none"
    return ", ".join(
        f"table {number} ({seats} seat{'' if seats == 1 else 's'})" for number, seats in tables
    )


def _slot_text(snapshot: BookingSnapshot) -> str:
    return f"{snapshot.start:%d/%m/%Y} {snapshot.start:%H:%M}-{snapshot.end:%H:%M}"


def describe_changes(before: BookingSnapshot, after: BookingSnapshot) -> tuple[str, ...]:
    changes = []
    if (before.start, before.end) != (after.start, after.end):
        changes.append(f"Date and time: {_slot_text(before)} → {_slot_text(after)}")
    if before.party_size != after.party_size:
        changes.append(f"Party size: {before.party_size} → {after.party_size}")
    if before.tables != after.tables:
        changes.append(f"Tables: {format_tables(before.tables)} → {format_tables(after.tables)}")
    if before.requirements != after.requirements:
        changes.append("Party requirements have been updated")
    return tuple(changes)


def build_update(
    session: Session, booking_id: int, before: BookingSnapshot | None
) -> ReservationUpdate | None:
    """Compares the booking with `before`; None when there is nothing to tell the hiker."""
    after = booking_snapshot(session, booking_id)
    if before is None or after is None:
        return None
    changes = describe_changes(before, after)
    if not changes:  # e.g. the staff saved the same tables again
        return None
    booking = session.get(Booking, booking_id)
    user = session.get(User, booking.user_id)
    if user is None:
        return None
    return ReservationUpdate(
        recipient=user.email,
        hiker_name=f"{user.name} {user.surname}",
        reference=booking_reference(booking_id),
        current=after,
        changes=changes,
    )


def compose_update_email(update: ReservationUpdate) -> EmailMessage:
    current = update.current
    lines = [
        f"Hello {update.hiker_name},",
        "",
        "the hut staff has changed your reservation. Please check the new details",
        "and re-plan your trip if needed.",
        "",
        "What changed:",
        *[f"- {change}" for change in update.changes],
        "",
        "Your booking now:",
        f"Booking reference: {update.reference}",
        f"Date: {current.start:%d/%m/%Y}",
        f"Time slot: {current.start:%H:%M} - {current.end:%H:%M}",
        f"Party size: {current.party_size}",
        f"Tables: {format_tables(current.tables)}",
    ]
    if current.requirements:
        lines.append(f"Party requirements:\n{current.requirements}")
    lines += ["", "If the new details don't work for you, please contact the hut."]

    message = EmailMessage()
    message["Subject"] = f"Your booking {update.reference} has been updated"
    message["From"] = EMAIL_FROM
    message["To"] = update.recipient
    message.set_content("\n".join(lines))
    return message


def send_booking_update(update: ReservationUpdate) -> None:
    # runs after the change is committed: a failure here must not undo it, so it is only logged
    if not update.recipient:  # a guest without an email: there is no one to write to
        logger.info("No email address: update %s not sent", update.reference)
        return
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: update email %s not sent", update.reference)
        return
    try:
        message = compose_update_email(update)
        try:
            message.add_alternative(render_update_html(update), subtype="html")
        except Exception:  # the design must never stop the plain-text email from being sent
            logger.exception("HTML version of update %s not built: sending plain text only",
                             update.reference)
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Update email %s not sent", update.reference)


# ---------- overdue hike: email to the wardens ----------

UNKNOWN_HIKER = "Unknown hiker"  # the HTML templates need a name: a hike may have no hiker

@dataclass(frozen=True)
class PartyMemberAlert:
    name: str
    surname: str
    phone_number: str | None


@dataclass(frozen=True)
class OverdueAlert:
    # plain data, so the email doesn't depend on the job's db session
    hike_id: int
    hike_name: str
    destination_name: str
    start: datetime | None
    expected_arrival: datetime | None
    missing_hours: int
    points: tuple[str, ...]  # the points of interest the hike goes through
    hiker_name: str | None
    hiker_mobile: str | None
    emergency_contact: str | None
    party_members: tuple[PartyMemberAlert, ...] = ()


def compose_overdue_email(recipients: list[str], alert: OverdueAlert) -> EmailMessage:
    lines = [
        "Hello,",
        "",
        f"the hiker has not arrived: the hike is {alert.missing_hours} hours late.",
        "",
        f"Hike: {alert.hike_name}",
        f"Destination: {alert.destination_name}",
    ]
    if alert.start:
        lines.append(f"Departure: {alert.start.astimezone(HUT_TIMEZONE):%d/%m/%Y %H:%M}")
    if alert.expected_arrival:
        lines.append(f"Expected arrival: {alert.expected_arrival.astimezone(HUT_TIMEZONE):%d/%m/%Y %H:%M}")
    if alert.points:
        lines.append("Points of interest on the route:")
        lines += [f"- {point}" for point in alert.points]
    if alert.hiker_name:
        lines.append(f"Hiker: {alert.hiker_name}")
    if alert.hiker_mobile:
        lines.append(f"Hiker mobile number: {alert.hiker_mobile}")
    if alert.emergency_contact:
        lines.append(f"Emergency contact: {alert.emergency_contact}")
    if alert.party_members:
        lines.append("Party members:")
        for member in alert.party_members:
            name = f"{member.name.strip()} {member.surname.strip()}"
            phone = f" ({member.phone_number.strip()})" if member.phone_number and member.phone_number.strip() else ""
            lines.append(f"- {name}{phone}")

    message = EmailMessage()
    # unique per hike: hikes copied from the same popular hike share the name
    hiker = f" - {alert.hiker_name}" if alert.hiker_name else ""
    message["Subject"] = f"Overdue hike #{alert.hike_id}{hiker} - {alert.missing_hours}h late"
    message["From"] = EMAIL_FROM
    message["To"] = ", ".join(recipients)
    message.set_content("\n".join(lines))
    return message


def send_overdue_alert(recipients: list[str], alert: OverdueAlert) -> None:
    # runs after the notification is committed: a failure here is only logged
    if not recipients:
        logger.warning("No warden with an email: overdue alert for hike #%d not sent", alert.hike_id)
        return
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: overdue alert for hike #%d not sent", alert.hike_id)
        return

    try:
        message = compose_overdue_email(recipients, alert)
        try:
            message.add_alternative(render_overdue_hike_html(
                hiker_name=alert.hiker_name or UNKNOWN_HIKER,
                hike_name=alert.hike_name,
                destination_name=alert.destination_name,
                expected_arrival=alert.expected_arrival.astimezone(HUT_TIMEZONE),
                missing_hours=alert.missing_hours,
                hiker_mobile=alert.hiker_mobile,
                emergency_contact=alert.emergency_contact,
                points=alert.points,
                party_members=alert.party_members,
            ), subtype="html")
        except Exception:  # the design must never stop the plain-text alert from being sent
            logger.exception("HTML version of overdue alert for hike #%d not built: sending plain text only",
                             alert.hike_id)
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Overdue alert for hike #%d not sent", alert.hike_id)


# ---------- overdue hike solved: email to the wardens ----------

@dataclass(frozen=True)
class ArrivalAlert:
    # the hiker of an overdue hike confirmed the safe arrival: the emergency is over
    hike_id: int
    hike_name: str
    destination_name: str
    expected_arrival: datetime
    arrived_at: datetime
    hiker_name: str | None
    hiker_mobile: str | None


def format_delay(alert: ArrivalAlert) -> str:
    minutes = max(0, int((alert.arrived_at - alert.expected_arrival).total_seconds() // 60))
    return f"{minutes // 60}h {minutes % 60:02d}m"


def compose_arrival_email(recipients: list[str], alert: ArrivalAlert) -> EmailMessage:
    lines = [
        "Hello,",
        "",
        "the hiker of an overdue hike confirmed the safe arrival: the emergency is over.",
        "",
        f"Hike: {alert.hike_name}",
        f"Destination: {alert.destination_name}",
        f"Expected arrival: {alert.expected_arrival.astimezone(HUT_TIMEZONE):%d/%m/%Y %H:%M}",
        f"Arrival confirmed: {alert.arrived_at.astimezone(HUT_TIMEZONE):%d/%m/%Y %H:%M}",
        f"Late by: {format_delay(alert)}",
    ]
    if alert.hiker_name:
        lines.append(f"Hiker: {alert.hiker_name}")
    if alert.hiker_mobile:
        lines.append(f"Hiker mobile number: {alert.hiker_mobile}")

    message = EmailMessage()
    # same "#id - hiker" as the overdue emails, so the two end up next to each other
    hiker = f" - {alert.hiker_name}" if alert.hiker_name else ""
    message["Subject"] = f"Hike #{alert.hike_id}{hiker} - arrived safely"
    message["From"] = EMAIL_FROM
    message["To"] = ", ".join(recipients)
    message.set_content("\n".join(lines))
    return message


def send_hike_arrived(recipients: list[str], alert: ArrivalAlert) -> None:
    # runs after the safe arrival is committed (background task): a failure here is only logged
    if not recipients:
        logger.warning("No warden with an email: arrival of hike #%d not sent", alert.hike_id)
        return
    if not SMTP_HOST:
        logger.warning("SMTP_HOST not set: arrival of hike #%d not sent", alert.hike_id)
        return

    try:
        message = compose_arrival_email(recipients, alert)
        try:
            message.add_alternative(render_hiker_returned_html(
                hiker_name=alert.hiker_name or UNKNOWN_HIKER,
                hike_name=alert.hike_name,
                destination_name=alert.destination_name,
                expected_arrival=alert.expected_arrival.astimezone(HUT_TIMEZONE),
                arrived_at=alert.arrived_at.astimezone(HUT_TIMEZONE),
            ), subtype="html")
        except Exception:  # the design must never stop the plain-text email from being sent
            logger.exception("HTML version of arrival of hike #%d not built: sending plain text only",
                             alert.hike_id)
        _send(message)
    except (smtplib.SMTPException, OSError, ValueError):  # ValueError: malformed address
        logger.exception("Arrival of hike #%d not sent", alert.hike_id)
