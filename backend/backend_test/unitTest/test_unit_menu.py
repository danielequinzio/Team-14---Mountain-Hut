from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException, Response

from app.models import Menu, MenuCreate, MenuPatch, PublicMenu
from app.routers import menu as menu_router
from app.services import menu as menu_service


USER = SimpleNamespace(id=5, role="warden")


def public_menu(menu_id=1):
    return PublicMenu(
        id=menu_id,
        text_menu="Soup and bread",
        predefined=True,
        is_editable=True,
    )


class FakeSession:
    def __init__(self, *, rows=None, menu=None):
        self.rows = list(rows or [])
        self.menu = menu
        self.added = []
        self.commits = 0
        self.refreshed = []

    def exec(self, query):
        rows = self.rows.pop(0)
        return SimpleNamespace(all=lambda: rows)

    def get(self, model, identifier):
        return self.menu

    def add(self, obj):
        self.added.append(obj)

    def commit(self):
        self.commits += 1

    def refresh(self, obj):
        self.refreshed.append(obj)


def test_get_predefined_menus_returns_public_menu_responses(monkeypatch):
    menus = [Menu(id=1, text_menu="Soup", predefined=True)]
    expected = [public_menu()]
    session = FakeSession(rows=[menus])
    make_public_menus = Mock(return_value=expected)
    monkeypatch.setattr(menu_router, "public_menus", make_public_menus)

    result = menu_router.get_predefined_menus(session, USER)

    assert result == expected
    make_public_menus.assert_called_once_with(session, menus)


def test_get_menu_returns_public_menu_response(monkeypatch):
    menu = Menu(id=1, text_menu="Soup", predefined=False)
    expected = public_menu()
    session = FakeSession(menu=menu)
    make_public_menu = Mock(return_value=expected)
    monkeypatch.setattr(menu_router, "public_menu", make_public_menu)

    result = menu_router.get_menu(1, session)

    assert result == expected
    make_public_menu.assert_called_once_with(session, menu)


def test_get_menu_returns_404_for_unknown_menu(monkeypatch):
    session = FakeSession()
    make_public_menu = Mock()
    monkeypatch.setattr(menu_router, "public_menu", make_public_menu)

    with pytest.raises(HTTPException) as exc:
        menu_router.get_menu(99, session)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Menu not found"
    make_public_menu.assert_not_called()


def test_create_menu_persists_menu_and_returns_public_response(monkeypatch):
    expected = public_menu()
    session = FakeSession()
    make_public_menu = Mock(return_value=expected)
    monkeypatch.setattr(menu_router, "public_menu", make_public_menu)

    result = menu_router.create_menu(
        MenuCreate(text_menu=" Soup and bread ", predefined=True),
        session,
        USER,
    )

    created = session.added[0]
    assert result == expected
    assert created.text_menu == "Soup and bread"
    assert created.predefined is True
    assert session.commits == 1
    assert session.refreshed == [created]
    make_public_menu.assert_called_once_with(session, created)


def test_patch_menu_delegates_update_and_returns_public_response(monkeypatch):
    menu = Menu(id=2, text_menu="Updated menu", predefined=False)
    data = MenuPatch(text_menu="Updated menu")
    expected = public_menu(menu_id=2)
    update = Mock(return_value=menu)
    make_public_menu = Mock(return_value=expected)
    monkeypatch.setattr(menu_router, "update_unassigned_menu", update)
    monkeypatch.setattr(menu_router, "public_menu", make_public_menu)

    result = menu_router.patch_menu(2, data, FakeSession(), USER)

    assert result == expected
    update.assert_called_once()
    assert update.call_args.args[1:] == (2, data)
    make_public_menu.assert_called_once_with(update.call_args.args[0], menu)


def test_patch_menu_propagates_conflict_from_service(monkeypatch):
    update = Mock(
        side_effect=HTTPException(
            status_code=409,
            detail="Menu is assigned to one or more slots",
        )
    )
    monkeypatch.setattr(menu_router, "update_unassigned_menu", update)

    with pytest.raises(HTTPException) as exc:
        menu_router.patch_menu(2, MenuPatch(predefined=True), FakeSession(), USER)

    assert exc.value.status_code == 409


def test_delete_menu_deletes_through_service_and_returns_no_content(monkeypatch):
    delete = Mock()
    monkeypatch.setattr(menu_router, "delete_unassigned_menu", delete)

    result = menu_router.delete_menu(3, FakeSession(), USER)

    assert isinstance(result, Response)
    assert result.status_code == 204
    delete.assert_called_once()
    assert delete.call_args.args[1] == 3


def test_delete_menu_propagates_conflict_from_service(monkeypatch):
    delete = Mock(
        side_effect=HTTPException(
            status_code=409,
            detail="Menu is assigned to one or more slots",
        )
    )
    monkeypatch.setattr(menu_router, "delete_unassigned_menu", delete)

    with pytest.raises(HTTPException) as exc:
        menu_router.delete_menu(3, FakeSession(), USER)

    assert exc.value.status_code == 409


@pytest.mark.parametrize("make", [
    lambda m: menu_service.public_menu(None, m),
    lambda m: menu_service._public_menu(m, is_editable=True),
])
def test_public_menu_rejects_unsaved_menu(make):
    with pytest.raises(ValueError, match="unsaved menu"):
        make(Menu(text_menu="Soup"))


def test_replace_slot_menu_requires_source_or_text():
    with pytest.raises(HTTPException) as exc:
        menu_service.replace_slot_menu(None, None, None, None, False)

    assert exc.value.status_code == 422
    assert exc.value.detail == "source_menu_id or text_menu is required"
