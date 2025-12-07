from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Request
from sqlalchemy.orm import Session
from database import get_db
from schemas import (
    UserSchema,
    TokenSchema,
    UserResponse,
    RequestResetSchema,
    ResetPasswordSchema,
)
from auth import (
    get_password_hash,
    verify_password,
    decode_email_token,
    create_access_token,
    create_access_token,
    verify_reset_password_token,
    JWTError,
)
from repositories import users as users_repository
from services.cache import redis_client
from services.email import send_email, send_reset_password_email


router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def signup(
    body: UserSchema,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Реєструє нового користувача в системі.

    Створює нового користувача з хешованим паролем.
    Також має містити логіку відправки email для підтвердження.

    Params
    ------
    body : UserSchema
        Дані для реєстрації (email, username, password).
    background_tasks : BackgroundTasks
        Завдання для відправки email (виконується у фоновому режимі).
    request : Request
        Об'єкт запиту для формування URL підтвердження.
    db : Session
        Сесія бази даних SQLAlchemy.

    Raises
    ------
    HTTPException
        409 CONFLICT: Якщо обліковий запис з такою поштою вже існує.

    Returns
    -------
    UserResponse
        Об'єкт нового користувача (статус 201 CREATED).
    """
    user = users_repository.get_user_by_email(body.email, db)
    if user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Account already exists"
        )

    hashed_password = get_password_hash(body.password)
    new_user = users_repository.create_user(body, hashed_password, db)

    host = request.base_url
    background_tasks.add_task(send_email, new_user.email, new_user.username, str(host))

    return new_user


@router.post("/login", response_model=TokenSchema)
async def login(body: UserSchema, db: Session = Depends(get_db)):
    """
    Аутентифікує користувача, кешує його у Redis та повертає JWT-токен доступу.

    Params
    ------
    body : UserSchema
        Облікові дані користувача (email, password).
    db : Session
        Сесія бази даних SQLAlchemy.

    Raises
    ------
    HTTPException
        401 UNAUTHORIZED: Невірні облікові дані або email не підтверджений.

    Returns
    -------
    TokenSchema
        Об'єкт, що містить access_token та token_type (bearer).
    """
    user = users_repository.get_user_by_email(body.email, db)

    if user is None or not verify_password(body.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    if not user.confirmed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Email not confirmed"
        )

    access_token = create_access_token(data={"sub": user.email, "id": user.id})

    if redis_client:
        try:
            user_data_json = UserResponse.from_orm(user).json()

            redis_client.set(f"user:{user.id}", user_data_json, ex=3600)
        except Exception as e:
            print(f"Error caching user {user.id} in Redis: {e}")

    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/confirmed_email/{token}")
async def confirmed_email(token: str, db: Session = Depends(get_db)):
    """
    Підтверджує електронну пошту користувача за допомогою токена.

    Params
    ------
    token : str
        Токен, отриманий з email користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Raises
    ------
    HTTPException
        400 BAD REQUEST: Токен недійсний або термін дії закінчився.
        404 NOT FOUND: Користувача, пов'язаного з токеном, не знайдено.

    Returns
    -------
    dict
        Повідомлення про успішне підтвердження або про те, що пошта вже підтверджена.
    """
    email = decode_email_token(token)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification failed or token expired",
        )

    user = users_repository.confirm_user_email(email, db)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Verification failed or User not found",
        )

    if user.confirmed:
        return {"message": "Your email is already confirmed"}

    return {"message": "Email confirmed successfully"}


@router.post("/request_reset_password", status_code=status.HTTP_200_OK)
async def request_reset_password(
    body: RequestResetSchema,
    db: Session = Depends(get_db),
    host: str = "http://localhost:8000",
):
    """
    Обробляє запит на скидання пароля: генерує токен та надсилає його на пошту.
    """
    user = users_repository.get_user_by_email(body.email, db)

    if user:
        await send_reset_password_email(user.email, user.username, host)

    return {"message": "If the user exists, a password reset email has been sent."}


@router.post("/reset_password/{token}", status_code=status.HTTP_200_OK)
async def reset_password(
    token: str, body: ResetPasswordSchema, db: Session = Depends(get_db)
):
    """
    Встановлює новий пароль, використовуючи наданий токен.
    """
    try:
        email = verify_reset_password_token(token)

        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired reset token",
            )

        updated_user = users_repository.update_password(email, body.password, db)

        if updated_user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        return {"message": "Password successfully updated."}

    except HTTPException as e:
        raise e
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired reset token",
        )
