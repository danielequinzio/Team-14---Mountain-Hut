from datetime import datetime

from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.database import transaction
from app.models import Menu, MenuPatch, PublicMenu, Slot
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


def _public_menu(menu: Menu, is_editable: bool) -> PublicMenu:
    if menu.id is None:
        raise ValueError("Cannot create a response for an unsaved menu")
    return PublicMenu(
        id=menu.id,
        text_menu=menu.text_menu,
        predefined=menu.predefined,
        is_editable=is_editable,
    )


def public_menu(session: Session, menu: Menu) -> PublicMenu:
    if menu.id is None:
        raise ValueError("Cannot create a response for an unsaved menu")
    assigned_slot = session.exec(
        select(Slot.id).where(Slot.menu_id == menu.id)
    ).first()
    return _public_menu(menu, is_editable=assigned_slot is None)


def public_menus(session: Session, menus: list[Menu]) -> list[PublicMenu]:
    assigned_menu_ids = set(
        session.exec(
            select(Slot.menu_id).where(Slot.menu_id.is_not(None))
        ).all()
    )
    return [
        _public_menu(menu, is_editable=menu.id not in assigned_menu_ids)
        for menu in menus
    ]


def replace_slot_menu(
    session: Session,
    slot: Slot,
    source_menu_id: int | None,
    text_menu: str | None,
    predefined: bool,
) -> Menu:
    if source_menu_id is not None:
        source_menu = session.get(Menu, source_menu_id)
        if source_menu is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu not found")
        if text_menu is None or text_menu == source_menu.text_menu:
            if slot.menu_id != source_menu.id:
                with transaction(session):
                    slot.menu_id = source_menu.id
                    session.add(slot)
            return source_menu
    if text_menu is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "source_menu_id or text_menu is required",
        )

    current_menu = session.get(Menu, slot.menu_id) if slot.menu_id is not None else None
    if current_menu is not None and current_menu.text_menu == text_menu:
        return current_menu

    menu = Menu(text_menu=text_menu, predefined=predefined)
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


def _get_unassigned_menu(session: Session, menu_id: int) -> Menu:
    menu = session.get(Menu, menu_id)
    if menu is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu not found")

    assigned_slot = session.exec(
        select(Slot).where(Slot.menu_id == menu_id)
    ).first()
    if assigned_slot is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Menu is assigned to one or more slots",
        )
    return menu


def update_unassigned_menu(session: Session, menu_id: int, data: MenuPatch) -> Menu:
    with transaction(session):
        menu = _get_unassigned_menu(session, menu_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(menu, field, value)
        session.add(menu)
    session.refresh(menu)
    return menu


def delete_unassigned_menu(session: Session, menu_id: int) -> None:
    with transaction(session):
        menu = _get_unassigned_menu(session, menu_id)
        session.delete(menu)
