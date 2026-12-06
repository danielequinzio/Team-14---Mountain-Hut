"""
Integration tests of the menu endpoints (/menus).

The routes run against the real test db created by conftest.py and the real
authentication (the as_warden override is removed: the user logs in for real).
Each test inserts only the rows it needs. Run from the backend folder with:

      python -m pytest backend_test -v
"""
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import select

from app.main import app
from app.models import Menu, Roles, Slot, User
from app.services.auth import hash_password

URL = "/menus"
PASSWORD = "password123"
NOW = datetime(2030, 1, 10, 12, tzinfo=timezone.utc)
MENU_ASSIGNED = "Menu is assigned to one or more slots"


# ---------- Helpers ----------

def add_user(session, username: str, role: Roles) -> User:
    name, surname = username.split(".")
    user = User(username=username, name=name.title(), surname=surname.title(),
                email=f"{username}@mail.example", mobile_number="+39 333 000 0000",
                password_hash=hash_password(PASSWORD), role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def login(client, user: User):
    """Real login: the client keeps the session cookie for the next requests."""
    response = client.post("/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200
    return client


def add_menu(session, text_menu: str, predefined: bool = False,
             created_at: datetime | None = None) -> int:
    menu = Menu(text_menu=text_menu, predefined=predefined, created_at=created_at or NOW)
    session.add(menu)
    session.commit()
    return menu.id


def assign_to_slot(session, menu_id: int, created_by: int) -> None:
    """Puts the menu on a slot: from now on it can no longer be edited or deleted."""
    start = datetime(2030, 1, 10, 19, tzinfo=timezone.utc)
    session.add(Slot(start_time=start, end_time=start + timedelta(minutes=90),
                     created_by=created_by, menu_id=menu_id))
    session.commit()


def stored_menu(session, menu_id: int) -> Menu | None:
    session.expire_all()    # read what the api committed
    return session.get(Menu, menu_id)


def stored_menus(session) -> list[Menu]:
    session.expire_all()    # read what the api committed
    return session.exec(select(Menu)).all()


# ---------- Fixtures ----------

@pytest.fixture(autouse=True)
def real_auth(as_warden):
    """Removes the as_warden override of conftest.py: the real token and role checks run."""
    app.dependency_overrides.clear()


@pytest.fixture
def warden(session) -> User:
    return add_user(session, "luca.bonetti", Roles.WARDEN)


@pytest.fixture
def as_warden_client(client, warden):
    return login(client, warden)


# ---------- Tests: authentication ----------

@pytest.mark.parametrize("method, path", [
    ("get", URL),
    ("post", URL),
    ("patch", f"{URL}/1"),
    ("delete", f"{URL}/1"),
])
def test_anonymous_user_is_rejected(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_hiker_is_forbidden(client, session):
    login(client, add_user(session, "anna.rossi", Roles.HIKER))

    response = client.post(URL, json={"text_menu": "Barley soup"})

    assert response.status_code == 403
    assert response.json() == {"detail": "Not enough permissions"}
    assert stored_menus(session) == []


def test_employee_is_allowed(client, session):
    login(client, add_user(session, "giulia.ferrero", Roles.EMPLOYEE))

    assert client.get(URL).status_code == 200


# ---------- Tests: GET /menus ----------

def test_list_menus_empty(as_warden_client):
    response = as_warden_client.get(URL)

    assert response.status_code == 200
    assert response.json() == []


def test_list_menus_only_predefined_newest_first(as_warden_client, session):
    old = add_menu(session, "Polenta", predefined=True, created_at=NOW - timedelta(days=2))
    new = add_menu(session, "Barley soup", predefined=True, created_at=NOW)
    add_menu(session, "One-off menu", predefined=False)    # not offered for reuse

    response = as_warden_client.get(URL)

    assert response.status_code == 200
    assert [m["id"] for m in response.json()] == [new, old]


def test_list_menus_marks_assigned_menus_as_not_editable(as_warden_client, session, warden):
    free = add_menu(session, "Polenta", predefined=True, created_at=NOW - timedelta(days=1))
    assigned = add_menu(session, "Barley soup", predefined=True, created_at=NOW)
    assign_to_slot(session, assigned, warden.id)

    response = as_warden_client.get(URL)

    assert response.json() == [
        {"id": assigned, "text_menu": "Barley soup", "predefined": True, "is_editable": False},
        {"id": free, "text_menu": "Polenta", "predefined": True, "is_editable": True},
    ]


# ---------- Tests: GET /menus/{id} ----------

def test_get_menu_is_public(client, session):
    # no login: anyone can see a menu, predefined or not
    menu = add_menu(session, "Barley soup", predefined=False)

    response = client.get(f"{URL}/{menu}")

    assert response.status_code == 200
    assert response.json() == {
        "id": menu, "text_menu": "Barley soup", "predefined": False, "is_editable": True,
    }


def test_get_assigned_menu_is_not_editable(client, session, warden):
    menu = add_menu(session, "Barley soup")
    assign_to_slot(session, menu, warden.id)

    response = client.get(f"{URL}/{menu}")

    assert response.status_code == 200
    assert response.json()["is_editable"] is False


def test_get_menu_not_found(client):
    response = client.get(f"{URL}/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Menu not found"}


# ---------- Tests: POST /menus ----------

def test_create_menu(as_warden_client, session):
    response = as_warden_client.post(URL, json={"text_menu": "Barley soup"})

    assert response.status_code == 201
    body = response.json()
    assert body["text_menu"] == "Barley soup"
    assert body["predefined"] is False
    assert body["is_editable"] is True
    [stored] = stored_menus(session)
    assert stored.id == body["id"]


def test_created_predefined_menu_appears_in_list(as_warden_client):
    created = as_warden_client.post(URL, json={"text_menu": "Polenta", "predefined": True}).json()

    listed = as_warden_client.get(URL).json()

    assert [m["id"] for m in listed] == [created["id"]]


@pytest.mark.parametrize("payload", [
    {},
    {"text_menu": None},
    {"text_menu": ""},
    {"text_menu": "   "},
    {"text_menu": "x" * 2001},
])
def test_create_menu_invalid_body(as_warden_client, session, payload):
    assert as_warden_client.post(URL, json=payload).status_code == 422
    assert stored_menus(session) == []


# ---------- Tests: PATCH /menus/{id} ----------

def test_patch_menu_text(as_warden_client, session):
    menu = add_menu(session, "Polenta", predefined=True)

    response = as_warden_client.patch(f"{URL}/{menu}", json={"text_menu": "Barley soup"})

    assert response.status_code == 200
    assert response.json() == {
        "id": menu, "text_menu": "Barley soup", "predefined": True, "is_editable": True,
    }
    stored = stored_menu(session, menu)
    assert (stored.text_menu, stored.predefined) == ("Barley soup", True)    # predefined untouched


def test_patch_menu_predefined(as_warden_client, session):
    menu = add_menu(session, "Polenta", predefined=False)

    response = as_warden_client.patch(f"{URL}/{menu}", json={"predefined": True})

    assert response.status_code == 200
    assert response.json()["predefined"] is True
    stored = stored_menu(session, menu)
    assert (stored.text_menu, stored.predefined) == ("Polenta", True)    # text untouched


def test_patch_menu_not_found(as_warden_client):
    response = as_warden_client.patch(f"{URL}/999", json={"text_menu": "Barley soup"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Menu not found"}


def test_patch_assigned_menu_is_rejected(as_warden_client, session, warden):
    menu = add_menu(session, "Polenta")
    assign_to_slot(session, menu, warden.id)

    response = as_warden_client.patch(f"{URL}/{menu}", json={"text_menu": "Barley soup"})

    assert response.status_code == 409
    assert response.json() == {"detail": MENU_ASSIGNED}
    assert stored_menu(session, menu).text_menu == "Polenta"


@pytest.mark.parametrize("payload", [
    {},
    {"text_menu": None},
    {"predefined": None},
    {"text_menu": "   "},
    {"text_menu": "x" * 2001},
])
def test_patch_menu_invalid_body(as_warden_client, session, payload):
    menu = add_menu(session, "Polenta")

    assert as_warden_client.patch(f"{URL}/{menu}", json=payload).status_code == 422
    assert stored_menu(session, menu).text_menu == "Polenta"


# ---------- Tests: DELETE /menus/{id} ----------

def test_delete_menu(as_warden_client, session):
    menu = add_menu(session, "Polenta")

    response = as_warden_client.delete(f"{URL}/{menu}")

    assert response.status_code == 204
    assert response.content == b""
    assert stored_menu(session, menu) is None


def test_delete_menu_not_found(as_warden_client):
    response = as_warden_client.delete(f"{URL}/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Menu not found"}


def test_delete_assigned_menu_is_rejected(as_warden_client, session, warden):
    menu = add_menu(session, "Polenta")
    assign_to_slot(session, menu, warden.id)

    response = as_warden_client.delete(f"{URL}/{menu}")

    assert response.status_code == 409
    assert response.json() == {"detail": MENU_ASSIGNED}
    assert stored_menu(session, menu) is not None