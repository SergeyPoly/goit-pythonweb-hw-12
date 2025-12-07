from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, Role
from schemas import UserResponse
from services.roles import (
    RoleChecker,
)
from repositories import users as users_repository
from auth import get_current_user


router = APIRouter(prefix="/users", tags=["Users"])


@router.patch(
    "/avatar",
    response_model=UserResponse,
    # -------------------------------------------------------------
    # ЗАХИСТ: Доступ дозволено лише користувачам з роллю 'admin'
    # -------------------------------------------------------------
    dependencies=[Depends(RoleChecker([Role.admin]))],
)
def update_user_avatar_by_admin(
    new_avatar_url: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Дозволяє адміністратору оновити URL аватара для самого себе.

    Params
    ------
    new_avatar_url : str
        Новий URL аватара, який буде встановлений.
    db : Session
        Сесія бази даних.
    current_user : User
        Поточний авторизований користувач (повинен бути адміністратором).

    Returns
    -------
    UserResponse
        Об'єкт оновленого користувача.
    """
    updated_user = users_repository.update_user_avatar(
        current_user.email, new_avatar_url, db
    )

    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    return updated_user
