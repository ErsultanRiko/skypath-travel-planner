import os
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.config import ALLOWED_IMAGE_TYPES, MAX_IMAGE_SIZE_BYTES, UPLOAD_DIR
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserRead, UserUpdate, Token
from app.security import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Аутентификация и пользователи"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED, summary="Регистрация нового пользователя")
def register_user(user_data: UserCreate, response: Response, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже зарегистрирован",
        )
    new_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
        role="user",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token({"sub": str(new_user.id), "role": new_user.role})
    response.set_cookie(key="access_token", value=f"Bearer {token}", httponly=True, max_age=86400)
    return Token(access_token=token, user=UserRead.model_validate(new_user))


@router.post("/token", summary="OAuth2 авторизация (для Swagger UI)")
def login_oauth2(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    email = form_data.username.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": str(user.id), "role": user.role})
    response.set_cookie(key="access_token", value=f"Bearer {token}", httponly=True, max_age=86400)
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login", response_model=Token, summary="Вход пользователя по email и паролю")
def login_user(credentials: UserLogin, response: Response, db: Session = Depends(get_db)):
    email = credentials.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
        )
    token = create_access_token({"sub": str(user.id), "role": user.role})
    response.set_cookie(key="access_token", value=f"Bearer {token}", httponly=True, max_age=86400)
    return Token(access_token=token, user=UserRead.model_validate(user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Выход из системы")
def logout_user(response: Response):
    response.delete_cookie("access_token")


@router.get("/me", response_model=UserRead, summary="Получить профиль текущего пользователя")
def read_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserRead, summary="Обновить личные и контактные данные профиля")
def update_my_profile(
    patch: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    changes = patch.model_dump(exclude_unset=True)
    for field_name, val in changes.items():
        if isinstance(val, str):
            val = val.strip() or None
        setattr(current_user, field_name, val)

    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/me/avatar", response_model=UserRead, summary="Загрузить аватар пользователя")
async def upload_my_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый формат файла ({file.content_type}). Разрешены JPEG, PNG и WEBP.",
        )

    contents = await file.read()
    if len(contents) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Размер изображения превышает допустимый предел 5 МБ.",
        )

    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    unique_name = f"avatar_{current_user.id}_{uuid.uuid4().hex[:12]}{ext}"
    save_path = UPLOAD_DIR / unique_name
    with open(save_path, "wb") as buf:
        buf.write(contents)

    current_user.avatar_url = f"/static/uploads/{unique_name}"
    db.commit()
    db.refresh(current_user)
    return current_user
