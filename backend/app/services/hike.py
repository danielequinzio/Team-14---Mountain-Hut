import logging
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, col, select

from app.database import engine
from app.models import Hike, HikePoint, Notification, PartyMember, Point, User
from app.models.user import Roles
from app.services.notification import OverdueAlert, PartyMemberAlert, send_overdue_alert

logger = logging.getLogger(__name__)

FIRST_ALERT_HOURS = 2  # a hike is overdue after 2 hours of delay
LAST_ALERT_HOURS = 6   # the last notification is the one at 6 hours


def warden_emails(session: Session) -> list[str]:
    """Who gets the overdue-hike emails: every warden with an email."""
    return list(session.exec(
        select(User.email).where(User.role == Roles.WARDEN, col(User.email).is_not(None))
    ).all())


def check_overdue_hikes() -> None:
    """Runs every minute: one notification per overdue hike and per whole hour of delay (2 to 6).

    Hours missed (e.g. the server was down) are created too, each with its own email.
    """
    now = datetime.now(timezone.utc)  # sqlmodel stores and returns UTC datetimes with their timezone
    alerts: list[OverdueAlert] = []

    with Session(engine) as session:
        hikes = session.exec(
            select(Hike).where(
                Hike.arrived == False,     # noqa: E712
                Hike.suggested == False,   # noqa: E712
                col(Hike.expected_arrival) <= now - timedelta(hours=FIRST_ALERT_HOURS),
                col(Hike.expected_arrival) > now - timedelta(hours=LAST_ALERT_HOURS + 1),
            )
        ).all()

        party_members_by_hike: dict[int, list[PartyMemberAlert]] = {}
        hike_ids = [hike.id for hike in hikes if hike.id is not None]
        if hike_ids:
            party_members = session.exec(
                select(PartyMember)
                .where(col(PartyMember.hike_id).in_(hike_ids))
                .order_by(col(PartyMember.id))
            ).all()
            for member in party_members:
                party_members_by_hike.setdefault(member.hike_id, []).append(
                    PartyMemberAlert(member.name, member.surname, member.phone_number)
                )

        for hike in hikes:
            late_hours = int((now - hike.expected_arrival) // timedelta(hours=1))
            late_hours = min(late_hours, LAST_ALERT_HOURS)
            existing = set(session.exec(
                select(Notification.missing_hours).where(Notification.hike_id == hike.id)
            ).all())
            hiker = session.get(User, hike.hiker_id) if hike.hiker_id is not None else None
            points = tuple(session.exec(
                select(Point.name)
                .join(HikePoint, col(HikePoint.point_id) == col(Point.id))
                .where(HikePoint.hike_id == hike.id)
                .order_by(col(HikePoint.id))  # the order the points were added in
            ).all())

            new_hours = [hours for hours in range(FIRST_ALERT_HOURS, late_hours + 1) if hours not in existing]
            if not new_hours:
                continue
            # every missed hour gets its notification (the popups), but only the latest one is emailed
            session.add_all([Notification(hike_id=hike.id, missing_hours=hours) for hours in new_hours])
            alerts.append(OverdueAlert(
                hike_id=hike.id,
                hike_name=hike.name,
                destination_name=hike.destination_name,
                start=hike.start_time,
                expected_arrival=hike.expected_arrival,
                missing_hours=max(new_hours),
                points=points,
                hiker_name=f"{hiker.name} {hiker.surname}" if hiker else None,
                hiker_mobile=hiker.mobile_number if hiker else None,
                emergency_contact=hiker.emergency_contact if hiker else None,
                party_members=tuple(party_members_by_hike.get(hike.id, [])),
            ))

        if not alerts:
            return
        session.commit()

        wardens = warden_emails(session)

    # after the commit: a failed email must not undo the notifications
    logger.info("New overdue notifications for %d hike(s)", len(alerts))
    for alert in alerts:
        send_overdue_alert(list(wardens), alert)
