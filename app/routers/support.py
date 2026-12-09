from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.order import Order
from app.models.support import SupportMessage, SupportTicket
from app.models.user import User
from app.schemas.support import (
    SupportMessageCreate,
    SupportMessageRead,
    SupportStatusUpdate,
    SupportTicketCreateAdmin,
    SupportTicketCreateUser,
    SupportTicketRead,
    TicketStatus,
)
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/api/support", tags=["Служба поддержки и сообщения"])


def _serialize_ticket(ticket: SupportTicket, viewer_role: str) -> SupportTicketRead:
    unread = 0
    msgs_out: list[SupportMessageRead] = []
    for m in ticket.messages:
        if viewer_role == "admin" and not m.is_read_by_admin:
            unread += 1
        elif viewer_role != "admin" and not m.is_read_by_user:
            unread += 1
        msgs_out.append(
            SupportMessageRead(
                id=m.id,
                ticket_id=m.ticket_id,
                sender_id=m.sender_id,
                sender_role=m.sender_role,
                sender_name=m.sender_name,
                body=m.body,
                is_read_by_user=m.is_read_by_user,
                is_read_by_admin=m.is_read_by_admin,
                created_at=m.created_at,
            )
        )

    return SupportTicketRead(
        id=ticket.id,
        user_id=ticket.user_id,
        user_full_name=ticket.user.full_name if ticket.user else "Пользователь",
        user_email=ticket.user.email if ticket.user else "",
        order_id=ticket.order_id,
        initiated_by=ticket.initiated_by,
        subject=ticket.subject,
        status=TicketStatus(ticket.status),
        unread_count=unread,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        messages=msgs_out,
    )


@router.get("/unread-count", summary="Количество непрочитанных сообщений")
def get_unread_messages_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        count = db.query(SupportMessage).filter(SupportMessage.is_read_by_admin.is_(False)).count()
    else:
        count = (
            db.query(SupportMessage)
            .join(SupportTicket, SupportTicket.id == SupportMessage.ticket_id)
            .filter(
                SupportTicket.user_id == current_user.id,
                SupportMessage.is_read_by_user.is_(False),
            )
            .count()
        )
    return {"unread_count": count}


@router.get("/my", response_model=list[SupportTicketRead], summary="Мои обращения в поддержку и сообщения от администрации")
def get_my_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tickets = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
        .filter(SupportTicket.user_id == current_user.id)
        .order_by(SupportTicket.updated_at.desc(), SupportTicket.id.desc())
        .all()
    )
    return [_serialize_ticket(t, viewer_role=current_user.role) for t in tickets]


@router.post(
    "/",
    response_model=SupportTicketRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать обращение в службу поддержки (Пользователь)",
)
def create_user_ticket(
    payload: SupportTicketCreateUser,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.order_id is not None:
        order = db.query(Order).filter(Order.id == payload.order_id, Order.user_id == current_user.id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Указанное бронирование не найдено")

    now = datetime.now(timezone.utc)
    ticket = SupportTicket(
        user_id=current_user.id,
        order_id=payload.order_id,
        initiated_by="user",
        subject=payload.subject,
        status="open",
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    db.flush()

    msg = SupportMessage(
        ticket_id=ticket.id,
        sender_id=current_user.id,
        sender_role="user",
        sender_name=current_user.full_name,
        body=payload.message,
        is_read_by_user=True,
        is_read_by_admin=False,
        created_at=now,
    )
    db.add(msg)
    db.commit()

    created = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
        .filter(SupportTicket.id == ticket.id)
        .first()
    )
    return _serialize_ticket(created, viewer_role=current_user.role)


@router.get("/admin/users", summary="Список пользователей для выбора адресата (Админ)")
def list_users_for_admin(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {"id": u.id, "full_name": u.full_name, "email": u.email, "role": u.role}
        for u in users
    ]


@router.get("/admin/all", response_model=list[SupportTicketRead], summary="Все диалоги с пользователями (Админ)")
def get_all_tickets_admin(
    status_filter: Optional[TicketStatus] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    query = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
    )
    if status_filter is not None:
        query = query.filter(SupportTicket.status == status_filter.value)
    tickets = query.order_by(SupportTicket.updated_at.desc(), SupportTicket.id.desc()).all()
    return [_serialize_ticket(t, viewer_role="admin") for t in tickets]


@router.post(
    "/admin/contact",
    response_model=SupportTicketRead,
    status_code=status.HTTP_201_CREATED,
    summary="Инициировать диалог с пользователем (Админ)",
)
def admin_contact_user(
    payload: SupportTicketCreateAdmin,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target_user = db.query(User).filter(User.id == payload.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Указанный пользователь не найден")

    if payload.order_id is not None:
        order = db.query(Order).filter(Order.id == payload.order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Указанное бронирование не найдено")

    now = datetime.now(timezone.utc)
    ticket = SupportTicket(
        user_id=target_user.id,
        order_id=payload.order_id,
        initiated_by="admin",
        subject=payload.subject,
        status="answered",
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    db.flush()

    msg = SupportMessage(
        ticket_id=ticket.id,
        sender_id=admin_user.id,
        sender_role="admin",
        sender_name="Служба поддержки SkyPath",
        body=payload.message,
        is_read_by_user=False,
        is_read_by_admin=True,
        created_at=now,
    )
    db.add(msg)
    db.commit()

    created = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
        .filter(SupportTicket.id == ticket.id)
        .first()
    )
    return _serialize_ticket(created, viewer_role="admin")


@router.get("/{ticket_id}", response_model=SupportTicketRead, summary="Получить переписку по обращению и отметить прочитанным")
def get_ticket_detail(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
        .filter(SupportTicket.id == ticket_id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено")

    if current_user.role != "admin" and ticket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к этому обращению")

    changed = False
    for m in ticket.messages:
        if current_user.role == "admin" and not m.is_read_by_admin:
            m.is_read_by_admin = True
            changed = True
        elif current_user.role != "admin" and not m.is_read_by_user:
            m.is_read_by_user = True
            changed = True

    if changed:
        db.commit()
        db.refresh(ticket)

    return _serialize_ticket(ticket, viewer_role=current_user.role)


@router.post(
    "/{ticket_id}/messages",
    response_model=SupportTicketRead,
    status_code=status.HTTP_201_CREATED,
    summary="Отправить сообщение в диалог",
)
def reply_to_ticket(
    ticket_id: int,
    payload: SupportMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
        .filter(SupportTicket.id == ticket_id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено")

    if current_user.role != "admin" and ticket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к этому обращению")

    now = datetime.now(timezone.utc)
    is_admin = current_user.role == "admin"

    # Mark existing unread messages for sender as read
    for m in ticket.messages:
        if is_admin:
            m.is_read_by_admin = True
        else:
            m.is_read_by_user = True

    msg = SupportMessage(
        ticket_id=ticket.id,
        sender_id=current_user.id,
        sender_role="admin" if is_admin else "user",
        sender_name="Служба поддержки SkyPath" if is_admin else current_user.full_name,
        body=payload.body,
        is_read_by_user=not is_admin,
        is_read_by_admin=is_admin,
        created_at=now,
    )
    db.add(msg)
    ticket.status = "answered" if is_admin else "open"
    ticket.updated_at = now

    db.commit()
    db.refresh(ticket)
    return _serialize_ticket(ticket, viewer_role=current_user.role)


@router.patch("/{ticket_id}/status", response_model=SupportTicketRead, summary="Изменить статус обращения")
def update_ticket_status(
    ticket_id: int,
    payload: SupportStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(SupportTicket)
        .options(joinedload(SupportTicket.messages), joinedload(SupportTicket.user))
        .filter(SupportTicket.id == ticket_id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Обращение не найдено")

    if current_user.role != "admin" and ticket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Нет доступа к этому обращению")

    ticket.status = payload.status.value
    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    return _serialize_ticket(ticket, viewer_role=current_user.role)
