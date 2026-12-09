import math
import os
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import or_, func
from sqlalchemy.orm import Session, joinedload

from app.config import ALLOWED_IMAGE_TYPES, MAX_IMAGE_SIZE_BYTES, UPLOAD_DIR
from app.database import get_db
from app.models.destination import Category, Destination
from app.models.order import Order
from app.models.user import User
from app.schemas.destination import (
    CategoryCreate,
    CategoryRead,
    DestinationCreate,
    DestinationRead,
    DestinationUpdate,
    DifficultyLevel,
    PaginatedDestinations,
    TravelSeason,
)
from app.security import require_admin

router = APIRouter(prefix="/api/destinations", tags=["Туристические направления и категории"])


@router.get("/categories", response_model=list[CategoryRead], summary="Список категорий направлений")
def get_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.id).all()


@router.post(
    "/categories",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать категорию (Админ)",
)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    exists = db.query(Category).filter(
        or_(Category.name == payload.name, Category.slug == payload.slug)
    ).first()
    if exists:
        raise HTTPException(status_code=400, detail="Категория с таким названием или slug уже существует")
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить категорию (Админ)",
)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    db.delete(category)
    db.commit()


@router.get("/stats/summary", summary="Сводная статистика по турам и бронированиям")
def get_destinations_summary(db: Session = Depends(get_db)):
    total_destinations = db.query(Destination).count()
    total_categories = db.query(Category).count()
    total_orders = db.query(Order).count()
    total_users = db.query(User).count()
    total_revenue = db.query(func.coalesce(func.sum(Order.total_price), 0.0)).filter(
        Order.status != "cancelled"
    ).scalar()
    avg_price = db.query(func.coalesce(func.avg(Destination.price), 0.0)).scalar()
    avg_rating = db.query(func.coalesce(func.avg(Destination.rating), 0.0)).scalar()

    by_category = []
    for cat in db.query(Category).all():
        by_category.append({
            "category_id": cat.id,
            "name": cat.name,
            "icon": cat.icon,
            "count": len(cat.destinations),
        })

    return {
        "total_destinations": total_destinations,
        "total_categories": total_categories,
        "total_orders": total_orders,
        "total_users": total_users,
        "total_revenue": round(float(total_revenue or 0), 2),
        "average_price": round(float(avg_price or 0), 2),
        "average_rating": round(float(avg_rating or 0), 2),
        "by_category": by_category,
    }


@router.get("/", response_model=PaginatedDestinations, summary="Каталог направлений с поиском, фильтрами и пагинацией")
def list_destinations(
    q: Optional[str] = Query(default=None, description="Поиск по названию, стране, городу или описанию"),
    category_id: Optional[int] = Query(default=None, description="Фильтр по ID категории"),
    season: Optional[TravelSeason] = Query(default=None, description="Фильтр по сезону"),
    difficulty: Optional[DifficultyLevel] = Query(default=None, description="Фильтр по уровню сложности"),
    min_price: Optional[float] = Query(default=None, ge=0, description="Минимальная цена"),
    max_price: Optional[float] = Query(default=None, ge=0, description="Максимальная цена"),
    max_days: Optional[int] = Query(default=None, ge=1, description="Максимальная длительность (дней)"),
    sort_by: str = Query(default="featured", description="Сортировка: featured | price_asc | price_desc | rating | duration"),
    page: int = Query(default=1, ge=1, description="Номер страницы"),
    size: int = Query(default=6, ge=1, le=50, description="Количество элементов на странице"),
    db: Session = Depends(get_db),
):
    query = db.query(Destination).options(joinedload(Destination.category))

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Destination.title.ilike(pattern),
                Destination.country.ilike(pattern),
                Destination.city.ilike(pattern),
                Destination.description.ilike(pattern),
            )
        )
    if category_id is not None:
        query = query.filter(Destination.category_id == category_id)
    if season is not None:
        query = query.filter(Destination.season == season.value)
    if difficulty is not None:
        query = query.filter(Destination.difficulty == difficulty.value)
    if min_price is not None:
        query = query.filter(Destination.price >= min_price)
    if max_price is not None:
        query = query.filter(Destination.price <= max_price)
    if max_days is not None:
        query = query.filter(Destination.duration_days <= max_days)

    if sort_by == "price_asc":
        query = query.order_by(Destination.price.asc())
    elif sort_by == "price_desc":
        query = query.order_by(Destination.price.desc())
    elif sort_by == "rating":
        query = query.order_by(Destination.rating.desc())
    elif sort_by == "duration":
        query = query.order_by(Destination.duration_days.asc())
    else:
        query = query.order_by(Destination.is_featured.desc(), Destination.id.asc())

    total = query.count()
    pages = max(1, math.ceil(total / size))
    offset = (page - 1) * size
    items = query.offset(offset).limit(size).all()

    return PaginatedDestinations(
        items=items,
        total=total,
        page=page,
        size=size,
        pages=pages,
    )


@router.get("/{destination_id}", response_model=DestinationRead, summary="Получить подробную информацию о направлении")
def get_destination(destination_id: int, db: Session = Depends(get_db)):
    dest = (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.id == destination_id)
        .first()
    )
    if not dest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Туристическое направление с id={destination_id} не найдено",
        )
    return dest


@router.post(
    "/",
    response_model=DestinationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новое туристическое направление (Админ)",
)
def create_destination(
    payload: DestinationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.query(Category).filter(Category.id == payload.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Указанная категория не найдена")

    data = payload.model_dump()
    data["season"] = payload.season.value
    data["difficulty"] = payload.difficulty.value
    new_dest = Destination(**data)
    db.add(new_dest)
    db.commit()
    db.refresh(new_dest)
    return (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.id == new_dest.id)
        .first()
    )


@router.post(
    "/with-image",
    response_model=DestinationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать направление с загрузкой фото (Form + File)",
)
async def create_destination_with_image(
    title: str = Form(..., min_length=2, max_length=200),
    country: str = Form(..., min_length=2, max_length=100),
    city: str = Form(..., min_length=2, max_length=100),
    category_id: int = Form(..., gt=0),
    season: TravelSeason = Form(TravelSeason.all_year),
    difficulty: DifficultyLevel = Form(DifficultyLevel.easy),
    duration_days: int = Form(..., ge=1, le=60),
    price: float = Form(..., gt=0),
    available_slots: int = Form(20, ge=0),
    description: str = Form(..., min_length=10),
    itinerary: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Указанная категория не найдена")

    image_url = "/static/images/dest_borovoe.svg"
    if image and image.filename:
        if image.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Недопустимый тип файла: {image.content_type}. Разрешены JPEG, PNG, WEBP.",
            )
        contents = await image.read()
        if len(contents) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Размер изображения превышает допустимый предел 5 МБ.",
            )
        ext = os.path.splitext(image.filename)[1].lower() or ".jpg"
        unique_name = f"{uuid.uuid4().hex}{ext}"
        with open(UPLOAD_DIR / unique_name, "wb") as f:
            f.write(contents)
        image_url = f"/static/uploads/{unique_name}"

    new_dest = Destination(
        title=title.strip(),
        country=country.strip(),
        city=city.strip(),
        category_id=category_id,
        season=season.value,
        difficulty=difficulty.value,
        duration_days=duration_days,
        price=price,
        available_slots=available_slots,
        description=description.strip(),
        itinerary=itinerary,
        image_url=image_url,
    )
    db.add(new_dest)
    db.commit()
    db.refresh(new_dest)
    return (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.id == new_dest.id)
        .first()
    )


@router.put("/{destination_id}", response_model=DestinationRead, summary="Полное обновление направления (Админ)")
def update_destination_full(
    destination_id: int,
    payload: DestinationCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")

    category = db.query(Category).filter(Category.id == payload.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Указанная категория не найдена")

    data = payload.model_dump()
    data["season"] = payload.season.value
    data["difficulty"] = payload.difficulty.value
    for key, val in data.items():
        setattr(dest, key, val)

    db.commit()
    db.refresh(dest)
    return (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.id == dest.id)
        .first()
    )


@router.patch("/{destination_id}", response_model=DestinationRead, summary="Частичное обновление направления (Админ)")
def update_destination_partial(
    destination_id: int,
    patch: DestinationUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")

    changes = patch.model_dump(exclude_unset=True)
    if "category_id" in changes:
        cat = db.query(Category).filter(Category.id == changes["category_id"]).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Указанная категория не найдена")
    if "season" in changes and changes["season"] is not None:
        changes["season"] = changes["season"].value
    if "difficulty" in changes and changes["difficulty"] is not None:
        changes["difficulty"] = changes["difficulty"].value

    for key, val in changes.items():
        setattr(dest, key, val)

    db.commit()
    db.refresh(dest)
    return (
        db.query(Destination)
        .options(joinedload(Destination.category))
        .filter(Destination.id == dest.id)
        .first()
    )


@router.delete(
    "/{destination_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить направление (Админ)",
)
def delete_destination(
    destination_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")
    db.delete(dest)
    db.commit()


@router.post("/{destination_id}/upload-image", summary="Загрузить фото обложки направления")
async def upload_destination_image(
    destination_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")

    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый формат файла ({file.content_type}). Разрешены только JPEG, PNG и WEBP.",
        )

    contents = await file.read()
    if len(contents) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл превышает максимально допустимый размер 5 МБ.",
        )

    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    save_path = UPLOAD_DIR / unique_name
    with open(save_path, "wb") as buffer:
        buffer.write(contents)

    dest.image_url = f"/static/uploads/{unique_name}"
    db.commit()

    return {
        "destination_id": dest.id,
        "filename": unique_name,
        "image_url": dest.image_url,
        "size_bytes": len(contents),
    }
