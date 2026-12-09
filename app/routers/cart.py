from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.destination import Destination
from app.models.order import CartItem, PromoCode
from app.models.user import User
from app.schemas.order import (
    CartItemCreate,
    CartItemRead,
    CartItemUpdate,
    CartSummary,
    DestinationShort,
)
from app.security import get_current_user

router = APIRouter(prefix="/api/cart", tags=["Планировщик и корзина путешествий"])


def _build_cart_summary(db: Session, user_id: int, promo_code: Optional[str] = None) -> CartSummary:
    raw_items = (
        db.query(CartItem)
        .options(joinedload(CartItem.destination))
        .filter(CartItem.user_id == user_id)
        .all()
    )

    items_out: list[CartItemRead] = []
    total_travelers = 0
    total_days = 0
    subtotal_price = 0.0

    for item in raw_items:
        if not item.destination:
            continue
        item_subtotal = round(item.destination.price * item.travelers_count, 2)
        subtotal_price += item_subtotal
        total_travelers += item.travelers_count
        total_days += item.destination.duration_days
        items_out.append(
            CartItemRead(
                id=item.id,
                destination_id=item.destination_id,
                travelers_count=item.travelers_count,
                start_date=item.start_date,
                notes=item.notes,
                subtotal=item_subtotal,
                destination=DestinationShort.model_validate(item.destination),
            )
        )

    discount_amount = 0.0
    applied_promo = None
    if promo_code and promo_code.strip() and subtotal_price > 0:
        promo = (
            db.query(PromoCode)
            .filter(PromoCode.code == promo_code.strip().upper(), PromoCode.is_active.is_(True))
            .first()
        )
        if promo:
            applied_promo = promo.code
            discount_amount = round(subtotal_price * (promo.discount_percent / 100.0), 2)

    final_price = max(0.0, round(subtotal_price - discount_amount, 2))

    return CartSummary(
        items=items_out,
        total_items=len(items_out),
        total_travelers=total_travelers,
        total_days=total_days,
        subtotal_price=round(subtotal_price, 2),
        discount_amount=discount_amount,
        final_price=final_price,
        applied_promo=applied_promo,
    )


@router.get("/", response_model=CartSummary, summary="Получить текущий план путешествия (корзину)")
def get_cart(
    promo_code: Optional[str] = Query(default=None, description="Необязательный промокод для расчёта скидки"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _build_cart_summary(db, current_user.id, promo_code)


@router.post("/items", response_model=CartSummary, status_code=status.HTTP_201_CREATED, summary="Добавить направление в план путешествия")
def add_to_cart(
    payload: CartItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dest = db.query(Destination).filter(Destination.id == payload.destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Туристическое направление не найдено")

    existing = (
        db.query(CartItem)
        .filter(
            CartItem.user_id == current_user.id,
            CartItem.destination_id == payload.destination_id,
            CartItem.start_date == payload.start_date,
        )
        .first()
    )

    if existing:
        new_count = existing.travelers_count + payload.travelers_count
        if new_count > dest.available_slots:
            raise HTTPException(
                status_code=400,
                detail=f"Недостаточно свободных мест. Доступно: {dest.available_slots}",
            )
        existing.travelers_count = new_count
        if payload.notes:
            existing.notes = payload.notes
    else:
        if payload.travelers_count > dest.available_slots:
            raise HTTPException(
                status_code=400,
                detail=f"Недостаточно свободных мест. Доступно: {dest.available_slots}",
            )
        new_item = CartItem(
            user_id=current_user.id,
            destination_id=payload.destination_id,
            travelers_count=payload.travelers_count,
            start_date=payload.start_date,
            notes=payload.notes,
        )
        db.add(new_item)

    db.commit()
    return _build_cart_summary(db, current_user.id)


@router.patch("/items/{item_id}", response_model=CartSummary, summary="Обновить количество туристов или дату в корзине")
def update_cart_item(
    item_id: int,
    patch: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(CartItem)
        .options(joinedload(CartItem.destination))
        .filter(CartItem.id == item_id, CartItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Позиция в плане путешествия не найдена")

    changes = patch.model_dump(exclude_unset=True)
    if "travelers_count" in changes and changes["travelers_count"] is not None:
        if item.destination and changes["travelers_count"] > item.destination.available_slots:
            raise HTTPException(
                status_code=400,
                detail=f"Доступно только {item.destination.available_slots} мест",
            )
        item.travelers_count = changes["travelers_count"]

    if "start_date" in changes and changes["start_date"] is not None:
        item.start_date = changes["start_date"]

    if "notes" in changes:
        item.notes = changes["notes"]

    db.commit()
    return _build_cart_summary(db, current_user.id)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить направление из плана путешествия")
def remove_cart_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(CartItem)
        .filter(CartItem.id == item_id, CartItem.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Позиция в плане путешествия не найдена")
    db.delete(item)
    db.commit()


@router.delete("/clear", status_code=status.HTTP_204_NO_CONTENT, summary="Очистить весь план путешествия")
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(CartItem).filter(CartItem.user_id == current_user.id).delete()
    db.commit()


@router.get("/promo/{code}", summary="Проверить промокод на скидку")
def check_promo_code(code: str, db: Session = Depends(get_db)):
    promo = (
        db.query(PromoCode)
        .filter(PromoCode.code == code.strip().upper(), PromoCode.is_active.is_(True))
        .first()
    )
    if not promo:
        raise HTTPException(status_code=404, detail="Промокод не найден или срок его действия истёк")
    return {
        "code": promo.code,
        "discount_percent": promo.discount_percent,
        "message": f"Промокод {promo.code} активирован. Скидка {promo.discount_percent}%",
    }
