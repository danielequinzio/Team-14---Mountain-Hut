from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from app.database import SessionDep
from app.models import Menu, MenuCreate, MenuPatch, PublicMenu
from app.services.menu import (
    delete_unassigned_menu,
    public_menu,
    public_menus,
    update_unassigned_menu,
)
from app.services.user import EmployeeOrWarden

router = APIRouter(prefix="/menus", tags=["menu"])


@router.get("", response_model=list[PublicMenu], status_code=200)
def get_predefined_menus(session: SessionDep, user: EmployeeOrWarden):
    # only the ready-made menus, newest first
    menus = session.exec(
        select(Menu).where(Menu.predefined).order_by(Menu.created_at.desc())
    ).all()
    return public_menus(session, menus)


@router.get("/{id}", response_model=PublicMenu, status_code=200)
def get_menu(id: int, session: SessionDep):
    # public: anyone can see a menu, predefined or not
    menu = session.get(Menu, id)
    if not menu:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Menu not found")
    return public_menu(session, menu)


@router.post("", response_model=PublicMenu, status_code=status.HTTP_201_CREATED)
def create_menu(data: MenuCreate, session: SessionDep, user: EmployeeOrWarden):
    menu = Menu(text_menu=data.text_menu, predefined=data.predefined)
    session.add(menu)
    session.commit()
    session.refresh(menu)
    return public_menu(session, menu)


@router.patch("/{id}", response_model=PublicMenu, status_code=status.HTTP_200_OK)
def patch_menu(
    id: int,
    data: MenuPatch,
    session: SessionDep,
    user: EmployeeOrWarden,
):
    menu = update_unassigned_menu(session, id, data)
    return public_menu(session, menu)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu(id: int, session: SessionDep, user: EmployeeOrWarden):
    delete_unassigned_menu(session, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)