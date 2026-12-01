from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException, Response

from app.models import Menu, PublicMenu, Slot, SlotMenuUpdate
from app.routers import slot as slot_router


USER = SimpleNamespace(id=5, role="warden")
HUT_TIMEZONE = ZoneInfo("Europe/Rome")


def make_slot():
    return Slot(
        id=7,
        start_time=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
        end_time=datetime(2030, 1, 1, 13, 0, tzinfo=HUT_TIMEZONE),
        created_by=USER.id,
    )


def test_update_slot_menu_checks_slot_and_returns_public_menu(monkeypatch):
    session = object()
    slot = make_slot()
    menu = Menu(id=11, text_menu="Soup", predefined=False)
    data = SlotMenuUpdate(text_menu="Soup")
    expected = PublicMenu(
        id=11,
        text_menu="Soup",
        predefined=False,
        is_editable=False,
    )
    get_slot = Mock(return_value=slot)
    replace_menu = Mock(return_value=menu)
    make_public_menu = Mock(return_value=expected)
    monkeypatch.setattr(slot_router, "get_future_slot", get_slot)
    monkeypatch.setattr(slot_router, "replace_slot_menu", replace_menu)
    monkeypatch.setattr(slot_router, "public_menu", make_public_menu)

    result = slot_router.update_slot_menu(7, data, session, USER)

    assert result == expected
    get_slot.assert_called_once_with(session, 7)
    replace_menu.assert_called_once_with(session, slot, None, "Soup", False)
    make_public_menu.assert_called_once_with(session, menu)


def test_update_slot_menu_does_not_change_started_slot(monkeypatch):
    session = object()
    get_slot = Mock(
        side_effect=HTTPException(
            status_code=400,
            detail="Cannot change the menu of a started or past slot",
        )
    )
    replace_menu = Mock()
    monkeypatch.setattr(slot_router, "get_future_slot", get_slot)
    monkeypatch.setattr(slot_router, "replace_slot_menu", replace_menu)

    with pytest.raises(HTTPException) as exc:
        slot_router.update_slot_menu(
            7, SlotMenuUpdate(text_menu="Soup"), session, USER
        )

    assert exc.value.status_code == 400
    replace_menu.assert_not_called()


def test_delete_slot_menu_checks_slot_and_removes_association(monkeypatch):
    session = object()
    slot = make_slot()
    get_slot = Mock(return_value=slot)
    remove_menu = Mock()
    monkeypatch.setattr(slot_router, "get_future_slot", get_slot)
    monkeypatch.setattr(slot_router, "remove_slot_menu", remove_menu)

    result = slot_router.delete_slot_menu(7, session, USER)

    assert isinstance(result, Response)
    assert result.status_code == 204
    get_slot.assert_called_once_with(session, 7)
    remove_menu.assert_called_once_with(session, slot)


def test_delete_slot_menu_does_not_remove_started_slot_menu(monkeypatch):
    session = object()
    get_slot = Mock(
        side_effect=HTTPException(
            status_code=400,
            detail="Cannot change the menu of a started or past slot",
        )
    )
    remove_menu = Mock()
    monkeypatch.setattr(slot_router, "get_future_slot", get_slot)
    monkeypatch.setattr(slot_router, "remove_slot_menu", remove_menu)

    with pytest.raises(HTTPException) as exc:
        slot_router.delete_slot_menu(7, session, USER)

    assert exc.value.status_code == 400
    remove_menu.assert_not_called()
