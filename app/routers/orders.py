from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.destination import Destination
from app.models.order import CartItem, Order, OrderItem, PromoCode
from app.models.user import User
from app.schemas.order import OrderCreate, OrderItemRead, OrderRead, OrderStatus, OrderStatusUpdate
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/api/orders", tags=["Бронирование и заказы"])


def _serialize_order(order: Order) -> OrderRead:
    return OrderRead(
        id=order.id,
        user_id=order.user_id,
        user_email=order.user.email if order.user else None,
        contact_phone=order.contact_phone,
        contact_email=order.contact_email,
        promo_code=order.promo_code,
        discount_amount=order.discount_amount,
        total_price=order.total_price,
        status=OrderStatus(order.status),
        created_at=order.created_at,
        items=[OrderItemRead.model_validate(i) for i in order.items],
    )


@router.post("/checkout", response_model=OrderRead, status_code=status.HTTP_201_CREATED, summary="Оформить бронирование тура из корзины")
def checkout_order(
    payload: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cart_items = (
        db.query(CartItem)
        .options(joinedload(CartItem.destination))
        .filter(CartItem.user_id == current_user.id)
        .all()
    )
    if not cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ваш план путешествия пуст. Добавьте хотя бы одно направление перед оформлением.",
        )

    subtotal = 0.0
    for item in cart_items:
        if not item.destination:
            raise HTTPException(status_code=400, detail="Одно из выбранных направлений больше недоступно")
        if item.travelers_count > item.destination.available_slots:
            raise HTTPException(
                status_code=400,
                detail=f"Недостаточно мест по направлению «{item.destination.title}» (осталось: {item.destination.available_slots})",
            )
        subtotal += item.destination.price * item.travelers_count

    discount_amount = 0.0
    applied_promo = None
    if payload.promo_code and payload.promo_code.strip():
        promo = (
            db.query(PromoCode)
            .filter(PromoCode.code == payload.promo_code.strip().upper(), PromoCode.is_active.is_(True))
            .first()
        )
        if not promo:
            raise HTTPException(status_code=400, detail="Указан недействительный промокод")
        applied_promo = promo.code
        discount_amount = round(subtotal * (promo.discount_percent / 100.0), 2)

    final_price = max(0.0, round(subtotal - discount_amount, 2))

    order = Order(
        user_id=current_user.id,
        contact_phone=payload.contact_phone.strip(),
        contact_email=(payload.contact_email or current_user.email).strip(),
        promo_code=applied_promo,
        discount_amount=discount_amount,
        total_price=final_price,
        status="confirmed",
    )
    db.add(order)
    db.flush()

    for item in cart_items:
        dest = item.destination
        dest.available_slots = max(0, dest.available_slots - item.travelers_count)
        order_item = OrderItem(
            order_id=order.id,
            destination_id=dest.id,
            destination_title=dest.title,
            country=dest.country,
            travelers_count=item.travelers_count,
            start_date=item.start_date,
            unit_price=dest.price,
            subtotal=round(dest.price * item.travelers_count, 2),
        )
        db.add(order_item)
        db.delete(item)

    db.commit()
    created = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.user))
        .filter(Order.id == order.id)
        .first()
    )
    return _serialize_order(created)


@router.get("/my", response_model=list[OrderRead], summary="История бронирований текущего пользователя")
def get_my_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orders = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.user))
        .filter(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return [_serialize_order(o) for o in orders]


@router.patch("/{order_id}/cancel", response_model=OrderRead, summary="Отменить своё бронирование")
def cancel_my_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.user))
        .filter(Order.id == order_id, Order.user_id == current_user.id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    if order.status == "cancelled":
        raise HTTPException(status_code=400, detail="Бронирование уже отменено")

    order.status = "cancelled"
    for item in order.items:
        if item.destination_id:
            dest = db.query(Destination).filter(Destination.id == item.destination_id).first()
            if dest:
                dest.available_slots += item.travelers_count

    db.commit()
    db.refresh(order)
    return _serialize_order(order)


@router.get("/admin/all", response_model=list[OrderRead], summary="Все бронирования пользователей (Админ)")
def get_all_orders_admin(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    orders = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.user))
        .order_by(Order.created_at.desc())
        .all()
    )
    return [_serialize_order(o) for o in orders]


@router.patch("/{order_id}/status", response_model=OrderRead, summary="Изменить статус бронирования (Админ)")
def update_order_status_admin(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.user))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")

    old_status = order.status
    new_status = payload.status.value
    if old_status != "cancelled" and new_status == "cancelled":
        for item in order.items:
            if item.destination_id:
                dest = db.query(Destination).filter(Destination.id == item.destination_id).first()
                if dest:
                    dest.available_slots += item.travelers_count

    order.status = new_status
    db.commit()
    db.refresh(order)
    return _serialize_order(order)
