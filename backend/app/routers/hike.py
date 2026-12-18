from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlmodel import col, func, select, update, delete

from datetime import datetime, timedelta, timezone

from app.database import SessionDep, transaction
from app.models import (
    ActiveHikePublic,
    CurrentUser,
    Hike,
    HikeCopy,
    HikeCreate,
    HikePoint,
    HikePublic,
    PartyMember,
    PartyMemberCreate,
    PartyMemberPublic,
    PartyDetails,
    Point,
    PointPublic,
    PopularHikeCreate,
    PopularHikePublic,
    Roles,
    User,
    Notification, 
    OverdueHikePublic,
)
from app.models.hike import HUT_TIMEZONE
from app.services.auth import require_role
from app.services.hike import warden_emails
from app.services.http import no_cache
from app.services.notification import ArrivalAlert, send_hike_arrived
from app.services.user import EmployeeOrWarden

router = APIRouter(prefix="/hike", tags=["hike"])


def _load_points(session: SessionDep, point_ids: list[int]) -> list[Point]:
    # every point must exist before anything is written; given back in the order asked
    points = session.exec(select(Point).where(col(Point.id).in_(point_ids))).all() if point_ids else []
    found = {point.id: point for point in points}
    missing = [point_id for point_id in point_ids if point_id not in found]
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Points not found: {missing}")
    return [found[point_id] for point_id in point_ids]


def _save_party_members(
    session: SessionDep,
    hike_id: int,
    party_members: list[PartyMemberCreate],
) -> None:
    session.add_all([
        PartyMember(
            hike_id=hike_id,
            name=member.name,
            surname=member.surname,
            phone_number=member.phone_number,
        )
        for member in party_members
    ])


def _party_members_of(session: SessionDep, hikes: list[Hike]) -> dict[int, list[PartyMemberPublic]]:
    hike_ids = [hike.id for hike in hikes]
    members = session.exec(
        select(PartyMember)
        .where(col(PartyMember.hike_id).in_(hike_ids))
        .order_by(PartyMember.id)
    ).all() if hike_ids else []
    result: dict[int, list[PartyMemberPublic]] = {hike_id: [] for hike_id in hike_ids}
    for member in members:
        result[member.hike_id].append(PartyMemberPublic.model_validate(member))
    return result


def _check_hike_times(session: SessionDep, hiker_id: int, start_time: datetime,
                      expected_arrival: datetime) -> None:
    # the hike must be registered before it begins (there is no other deadline)
    if start_time <= datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "The hike must be registered before its departure")

    # a hiker cannot have two overlapping hikes: the latest one is rejected.
    # hikes already ended (arrived) and suggested hikes (no hiker, no times) don't count
    overlapping = session.exec(
        select(Hike).where(
            Hike.hiker_id == hiker_id,
            Hike.suggested == False,    # noqa: E712
            Hike.arrived == False,      # noqa: E712
            col(Hike.start_time) < expected_arrival,
            col(Hike.expected_arrival) > start_time,
        )
    ).first()
    if overlapping:
        raise HTTPException(status.HTTP_409_CONFLICT, "The hike overlaps with another hike of yours")
    

@router.post("", response_model=HikePublic, status_code=status.HTTP_201_CREATED)
def create_hike(
    data: HikeCreate,
    session: SessionDep,
    user: Annotated[CurrentUser, Depends(require_role(Roles.HIKER))],
):
     # checked first: nothing is loaded or written for a hike that can't be registered
    _check_hike_times(session, user.id, data.start_time, data.expected_arrival)
    point_ids = data.point_ids or []
    # copied now: the commit below expires the loaded Point objects
    points_out = [PointPublic.model_validate(point) for point in _load_points(session, point_ids)]

    # the hike and its points are saved together, or not at all
    with transaction(session):
        hike = Hike(
            hiker_id=user.id,
            name=data.name,
            destination_name=data.destination_name,
            description=data.description,
            start_time=data.start_time,
            expected_arrival=data.expected_arrival,
            arrived=False,
            suggested=False,
            party_size=data.party_size, 
        )
        session.add(hike)
        session.flush()  # gives the hike its id
        session.add_all([HikePoint(hike_id=hike.id, point_id=point_id) for point_id in point_ids])
        _save_party_members(session, hike.id, data.party_members or [])

    session.refresh(hike)
    return HikePublic(
        **hike.model_dump(),
        points=points_out,
        party_members=_party_members_of(session, [hike])[hike.id],
    )  # points in the order the client sent them


@router.post("/popular", response_model=PopularHikePublic, status_code=status.HTTP_201_CREATED)
def create_popular_hike(data: PopularHikeCreate, session: SessionDep, user: EmployeeOrWarden):
    # names are unique among suggested hikes, ignoring case
    existing = session.exec(
        select(Hike).where(Hike.suggested == True, func.lower(Hike.name) == data.name.lower())  # noqa: E712
    ).first()
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "A popular hike with this name already exists")

    points = _load_points(session, data.point_ids)
    not_predefined = [point.id for point in points if not point.predefined]
    if not_predefined:
        # a suggested hike may only go through points of interest
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Not points of interest: {not_predefined}")

    # copied now: the commit below expires the loaded Point objects
    points_out = [PointPublic.model_validate(point) for point in points]

    # the hike and its points are saved together, or not at all
    with transaction(session):
        hike = Hike(
            name=data.name,
            destination_name=data.destination_name,
            description=data.description,
            duration_minutes=data.duration_minutes,
            suggested=True,  # no hiker and no times: a template the hikers can follow
        )
        session.add(hike)
        session.flush()  # gives the hike its id
        session.add_all([HikePoint(hike_id=hike.id, point_id=point.id) for point in points_out])

    session.refresh(hike)
    return PopularHikePublic(**hike.model_dump(), points=points_out)  # points in the order sent


def _points_of(session: SessionDep, hikes: list[Hike]) -> dict[int, list[PointPublic]]:
    # the points of all the hikes in one query, each hike's in the order they were added
    hike_ids = [hike.id for hike in hikes]
    rows = session.exec(
        select(HikePoint.hike_id, Point)
        .join(Point, Point.id == HikePoint.point_id)
        .where(col(HikePoint.hike_id).in_(hike_ids))
        .order_by(HikePoint.id)
    ).all() if hike_ids else []
    points: dict[int, list[PointPublic]] = {hike_id: [] for hike_id in hike_ids}
    for hike_id, point in rows:
        points[hike_id].append(PointPublic.model_validate(point))
    return points


@router.get("/popular", response_model=list[PopularHikePublic], status_code=status.HTTP_200_OK)
def get_popular_hikes(
    session: SessionDep,
    user: Annotated[CurrentUser, Depends(require_role(Roles.HIKER, Roles.EMPLOYEE, Roles.WARDEN))],
):
    # any logged-in user: the suggested hikes, shortest first
    hikes = list(session.exec(
        select(Hike).where(Hike.suggested == True).order_by(Hike.duration_minutes, Hike.name)  # noqa: E712
    ).all())
    points = _points_of(session, hikes)
    return [PopularHikePublic(**hike.model_dump(), points=points[hike.id]) for hike in hikes]


@router.get("/mine", response_model=list[HikePublic], status_code=status.HTTP_200_OK)
def get_my_hikes(
    session: SessionDep,
    user: Annotated[CurrentUser, Depends(require_role(Roles.HIKER))],
):
    # the logged-in hiker's hikes, newest first
    hikes = list(session.exec(
        select(Hike).where(Hike.hiker_id == user.id).order_by(col(Hike.start_time).desc())
    ).all())
    points = _points_of(session, hikes)
    party_members = _party_members_of(session, hikes)
    return [
        HikePublic(
            **hike.model_dump(),
            points=points[hike.id],
            party_members=party_members[hike.id],
        )
        for hike in hikes
    ]


ACTIVE_HIKE_LOOKAHEAD = timedelta(minutes=5)


@router.get(
    "/active",
    response_model=list[ActiveHikePublic],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(no_cache)],
)
def get_active_hikes(session: SessionDep, user: EmployeeOrWarden):
    # Include hikes about to start, so staff see them a few minutes ahead.
    cutoff = datetime.now(HUT_TIMEZONE) + ACTIVE_HIKE_LOOKAHEAD
    hikes_and_hikers = session.exec(
        select(Hike, User)
        .join(User, User.id == Hike.hiker_id)
        .where(
            Hike.suggested == False,  # noqa: E712
            Hike.arrived == False,  # noqa: E712
            col(Hike.start_time) <= cutoff,
            User.role == Roles.HIKER,
        )
        .order_by(Hike.expected_arrival, Hike.start_time)
    ).all()
    hikes = [hike for hike, _ in hikes_and_hikers]
    points = _points_of(session, hikes)
    party_members = _party_members_of(session, hikes)
    return [
        ActiveHikePublic(
            **hike.model_dump(),
            hiker_username=hiker.username,
            hiker_name=hiker.name,
            hiker_surname=hiker.surname,
            emergency_contact=hiker.emergency_contact,
            points=points[hike.id],
            party_members=party_members[hike.id],
        )
        for hike, hiker in hikes_and_hikers
    ]


@router.post("/popular/copy", response_model=HikePublic, status_code=status.HTTP_201_CREATED)
def copy_popular_hike(
    data: HikeCopy,
    session: SessionDep,
    user: Annotated[CurrentUser, Depends(require_role(Roles.HIKER))],
):
    # the hiker follows a popular hike: a new hike of theirs, with the same route and their own times
    popular = session.get(Hike, data.hike_id)
    if popular is None or not popular.suggested:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Popular hike not found")

    _check_hike_times(session, user.id, data.start_time, data.expected_arrival)

    # copied now: the commit below expires the loaded objects
    name, destination_name, description = popular.name, popular.destination_name, popular.description
    points_out = _points_of(session, [popular])[data.hike_id]

    # the hike and its points are saved together, or not at all
    with transaction(session):
        hike = Hike(
            hiker_id=user.id,
            name=name,
            destination_name=destination_name,
            description=description,
            start_time=data.start_time,
            expected_arrival=data.expected_arrival,
            arrived=False,
            suggested=False,
            party_size=data.party_size, 
        )
        session.add(hike)
        session.flush()  # gives the hike its id
        session.add_all([HikePoint(hike_id=hike.id, point_id=point.id) for point in points_out])
        _save_party_members(session, hike.id, data.party_members or [])

    session.refresh(hike)
    return HikePublic(
        **hike.model_dump(),
        points=points_out,
        party_members=_party_members_of(session, [hike])[hike.id],
    )  # same points, same order as the popular hike


@router.post("/{hike_id}/safeArrival", response_model=HikePublic, status_code=status.HTTP_200_OK)
def set_safe_arrival(
    hike_id: int,
    session: SessionDep,
    user: Annotated[CurrentUser, Depends(require_role(Roles.HIKER))],
    background_tasks: BackgroundTasks,
):
    # only the hiker's own hike: someone else's (or a popular one, with no hiker) looks like a missing one
    hike = session.exec(select(Hike).where(Hike.id == hike_id, Hike.hiker_id == user.id)).first()
    if hike is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hike not found")

    with transaction(session):  # the hike and its alerts together, or neither
        hike.arrived = True
        session.add(hike)
        # an overdue hike: its alerts become unseen again, so the staff popup is forced to be shown as the hiker arrived
        reset = session.exec(update(Notification).where(Notification.hike_id == hike_id).values(notified=False))
        was_overdue = reset.rowcount > 0  # the wardens got an overdue email: tell them it is over
    session.refresh(hike)

    if was_overdue:
        hiker = session.get(User, user.id)
        # after the commit, as a background task: a failed email must not undo the arrival
        background_tasks.add_task(send_hike_arrived, warden_emails(session), ArrivalAlert(
            hike_id=hike_id,
            hike_name=hike.name,
            destination_name=hike.destination_name,
            expected_arrival=hike.expected_arrival,
            arrived_at=datetime.now(timezone.utc),
            hiker_name=f"{hiker.name} {hiker.surname}" if hiker else None,
            hiker_mobile=hiker.mobile_number if hiker else None,
        ))

    return HikePublic(
        **hike.model_dump(),
        points=_points_of(session, [hike])[hike_id],
        party_members=_party_members_of(session, [hike])[hike_id],
    )


# ---------- MH-24: overdue hikes ----------

# how long a solved emergency (the hiker arrived after an alert) stays in the list,
# counted from the expected arrival: long enough for the staff page to show its popup
RETURNED_VISIBLE_HOURS = 24


@router.get(
    "/overdue",
    response_model=list[OverdueHikePublic],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(no_cache)],  # polled by the staff page: always the current state
)
def get_overdue_hikes(session: SessionDep, user: EmployeeOrWarden):
   
    returned_since = datetime.now(timezone.utc) - timedelta(hours=RETURNED_VISIBLE_HOURS)
    latest = (
        select(
            Notification.hike_id,
            func.max(Notification.missing_hours).label("missing_hours"),
            # true only when every notification was acknowledged: a newer one shows the popup again
            func.min(Notification.notified).label("notified"),
        )
        .group_by(Notification.hike_id)
        .subquery()
    )
    rows = session.exec(
        select(Hike, User, latest.c.missing_hours, latest.c.notified)
        .join(User, User.id == Hike.hiker_id)
        .join(latest, latest.c.hike_id == Hike.id)
        .where(
            Hike.suggested == False,  
            # still missing, or arrived after the alert not long ago (emergency solved)
            (Hike.arrived == False) | (col(Hike.expected_arrival) > returned_since),  
        )
        # the hikers who arrived (solved emergencies) first, then the missing ones; the most late first
        .order_by(col(Hike.arrived).desc(), latest.c.missing_hours.desc(), col(Hike.expected_arrival))
    ).all()
    hikes = [hike for hike, *_ in rows]
    points = _points_of(session, hikes)
    party_members = _party_members_of(session, hikes)
    return [
        OverdueHikePublic(
            **hike.model_dump(),
            hiker_username=hiker.username,
            hiker_name=hiker.name,
            hiker_surname=hiker.surname,
            hiker_mobile_number=hiker.mobile_number,
            emergency_contact=hiker.emergency_contact,
            missing_hours=missing_hours,
            notified=bool(notified),
            points=points[hike.id],
            party_members=party_members[hike.id],
        )
        for hike, hiker, missing_hours, notified in rows
    ]


def _hut_time(value: datetime) -> datetime:
    # sqlite gives the times back without offset: they are the hut's local time
    return value.replace(tzinfo=HUT_TIMEZONE) if value.tzinfo is None else value


@router.put("/{hike_id}/party", response_model=HikePublic, status_code=status.HTTP_200_OK)
def update_party(
    hike_id: int,
    data: PartyDetails,
    session: SessionDep,
    user: Annotated[CurrentUser, Depends(require_role(Roles.HIKER))],
):
    # only the hiker's own hike: someone else's looks like a missing one
    hike = session.exec(select(Hike).where(Hike.id == hike_id, Hike.hiker_id == user.id)).first()
    if hike is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hike not found")
    # the party can be given and updated until the hike starts (MH-23)
    if hike.arrived or _hut_time(hike.start_time) <= datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_409_CONFLICT, "The party can only be changed before the hike starts")

    # the new party replaces the old one: size and members together, or nothing
    with transaction(session):
        hike.party_size = data.party_size
        session.add(hike)
        session.exec(delete(PartyMember).where(PartyMember.hike_id == hike_id))
        _save_party_members(session, hike_id, data.party_members or [])

    session.refresh(hike)
    return HikePublic(
        **hike.model_dump(),
        points=_points_of(session, [hike])[hike_id],
        party_members=_party_members_of(session, [hike])[hike_id],
    )


@router.post("/{hike_id}/overdue/ack", status_code=status.HTTP_204_NO_CONTENT)
def acknowledge_overdue_hike(hike_id: int, session: SessionDep, user: EmployeeOrWarden) -> None:
    # "Got it" on the popup: the notifications sent so far are marked as seen. If the hiker is
    # still missing an hour later, the job sends a new one and the popup shows up again
    notifications = session.exec(select(Notification).where(Notification.hike_id == hike_id)).all()
    if not notifications:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No overdue notification for this hike")
    for notification in notifications:
        notification.notified = True
        session.add(notification)
    session.commit()
