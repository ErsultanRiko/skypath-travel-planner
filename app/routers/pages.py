import os
from typing import Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from app.config import TEMPLATES_DIR, UPLOAD_DIR
from app.database import get_db
from app.models.destination import Category, Destination
from app.models.user import User
from app.security import get_current_user_optional

router = APIRouter(tags=["Веб-страницы и формы"])
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

feedback_requests: list[dict] = []


@router.get("/", response_class=HTMLResponse, summary="Главная страница")
def home_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    categories = db.query(Category).order_by(Category.id).all()
    featured = (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.is_featured.is_(True))
        .limit(3)
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "current_user": current_user,
            "categories": categories,
            "featured": featured,
            "active_page": "home",
        },
    )


@router.get("/catalog", response_class=HTMLResponse, summary="Каталог всех туристических направлений")
def catalog_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    categories = db.query(Category).order_by(Category.id).all()
    total_destinations = db.query(Destination).count()
    return templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context={
            "current_user": current_user,
            "categories": categories,
            "total_destinations": total_destinations,
            "active_page": "catalog",
        },
    )


@router.get("/about", response_class=HTMLResponse, summary="О компании SkyPath")
def about_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    return templates.TemplateResponse(
        request=request,
        name="about.html",
        context={
            "current_user": current_user,
            "active_page": "about",
        },
    )


@router.get("/destinations/{destination_id}", response_class=HTMLResponse, summary="Страница туристического направления")
def destination_detail_page(
    destination_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    destination = (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.id == destination_id)
        .first()
    )
    if not destination:
        raise HTTPException(status_code=404, detail="Туристическое направление не найдено")

    return templates.TemplateResponse(
        request=request,
        name="destination_detail.html",
        context={
            "current_user": current_user,
            "destination": destination,
            "active_page": "catalog",
        },
    )


@router.get("/planner", response_class=HTMLResponse, summary="Страница планировщика маршрута")
def planner_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    return templates.TemplateResponse(
        request=request,
        name="planner.html",
        context={
            "current_user": current_user,
            "active_page": "planner",
        },
    )


@router.get("/profile", response_class=HTMLResponse, summary="Личный кабинет")
def profile_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={
            "current_user": current_user,
            "active_page": "profile",
        },
    )


@router.get("/login", response_class=HTMLResponse, summary="Страница входа и регистрации")
def login_page(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    if current_user:
        return RedirectResponse(url="/profile", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "current_user": None,
            "active_page": "login",
        },
    )


@router.get("/admin", response_class=HTMLResponse, summary="Панель управления")
def admin_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    categories = db.query(Category).order_by(Category.id).all()
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "current_user": current_user,
            "categories": categories,
            "active_page": "admin",
        },
    )


@router.post("/api/feedback", summary="Приём заявки на индивидуальный подбор тура")
def submit_travel_feedback(
    name: str = Form(..., min_length=2),
    contact: str = Form(..., min_length=5),
    preferred_season: str = Form("all_year"),
    budget: str = Form("До 300 000 ₸"),
    wishes: str = Form(...),
):
    entry = {
        "id": len(feedback_requests) + 1,
        "name": name.strip(),
        "contact": contact.strip(),
        "preferred_season": preferred_season,
        "budget": budget,
        "wishes": wishes.strip(),
    }
    feedback_requests.append(entry)
    return {
        "status": "ok",
        "message": f"Заявка принята, {entry['name']}. Персональный менеджер свяжется с вами по контакту {entry['contact']}.",
        "request": entry,
    }


@router.get("/api/files/{filename}", summary="Скачивание загруженного файла")
def download_uploaded_file(filename: str):
    safe_name = os.path.basename(filename)
    file_path = UPLOAD_DIR / safe_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Запрошенный файл не найден на сервере")
    return FileResponse(path=str(file_path), filename=safe_name)
