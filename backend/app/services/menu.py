from datetime import datetime

from fastapi import HTTPException, status
from sqlmodel import Session

from app.database import transaction
from app.models import Menu, Slot
from app.services.slot import HUT_TIMEZONE, slot_start


def get_future_slot(session: Session, slot_id: int) -> Slot:
    slot = session.get(Slot, slot_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")
    if slot_start(slot) <= datetime.now(HUT_TIMEZONE):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Cannot change the menu of a started or past slot",
        )
    return slot


def replace_slot_menu(session: Session, slot: Slot, text_menu: str) -> Menu:
    current_menu = session.get(Menu, slot.menu_id) if slot.menu_id is not None else None
    if current_menu is not None and current_menu.text_menu == text_menu:
        return current_menu

    menu = Menu(text_menu=text_menu)
    with transaction(session):
        session.add(menu)
        session.flush()
        slot.menu_id = menu.id
        session.add(slot)
    session.refresh(menu)
    return menu


def remove_slot_menu(session: Session, slot: Slot) -> None:
    if slot.menu_id is None:
        return

    with transaction(session):
        slot.menu_id = None
        session.add(slot)
