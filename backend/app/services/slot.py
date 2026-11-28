from datetime import datetime
from zoneinfo import ZoneInfo

from app.models import Slot


HUT_TIMEZONE = ZoneInfo("Europe/Rome")


def hut_time(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=HUT_TIMEZONE)
    return value.astimezone(HUT_TIMEZONE)


def slot_start(slot: Slot) -> datetime:
    return hut_time(slot.start_time)


def slot_end(slot: Slot) -> datetime:
    return hut_time(slot.end_time)
