from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.destination import Destination, Favorite, Review
from app.models.user import User
from app.schemas.destination import DestinationRead, ReviewCreate, ReviewRead, ReviewUpdate
from app.security import get_current_user

router = APIRouter(prefix="/api/social", tags=["Отзывы и избранное"])


def _recalc_destination_rating(db: Session, destination_id: int) -> None:
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        return
    avg_rating = db.query(func.avg(Review.rating)).filter(Review.destination_id == destination_id).scalar()
    dest.rating = round(float(avg_rating), 1) if avg_rating is not None else 4.8


def _serialize_review(r: Review, user_name: str | None = None, user_avatar: str | None = None) -> ReviewRead:
    return ReviewRead(
        id=r.id,
        destination_id=r.destination_id,
        destination_title=r.destination.title if r.destination else None,
        destination_country=r.destination.country if r.destination else None,
        user_id=r.user_id,
        user_name=user_name or (r.user.full_name if r.user else "Путешественник"),
        user_avatar=user_avatar if user_avatar is not None else (r.user.avatar_url if r.user else None),
        rating=r.rating,
        comment=r.comment,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


@router.get("/reviews/recent", response_model=list[ReviewRead], summary="Положительные отзывы путешественников для главной страницы")
def get_recent_positive_reviews(
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
):
    reviews = (
        db.query(Review)
        .options(joinedload(Review.user), joinedload(Review.destination))
        .filter(Review.rating >= 4)
        .order_by(Review.created_at.desc(), Review.id.desc())
        .limit(limit)
        .all()
    )
    return [_serialize_review(r) for r in reviews]


@router.get("/reviews/my", response_model=list[ReviewRead], summary="Все отзывы текущего пользователя")
def get_my_reviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reviews = (
        db.query(Review)
        .options(joinedload(Review.destination))
        .filter(Review.user_id == current_user.id)
        .order_by(Review.created_at.desc(), Review.id.desc())
        .all()
    )
    return [_serialize_review(r, user_name=current_user.full_name, user_avatar=current_user.avatar_url) for r in reviews]


@router.get("/destinations/{destination_id}/reviews", response_model=list[ReviewRead], summary="Отзывы по направлению")
def get_destination_reviews(destination_id: int, db: Session = Depends(get_db)):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")

    reviews = (
        db.query(Review)
        .options(joinedload(Review.user), joinedload(Review.destination))
        .filter(Review.destination_id == destination_id)
        .order_by(Review.created_at.desc(), Review.id.desc())
        .all()
    )
    return [_serialize_review(r) for r in reviews]


@router.post(
    "/destinations/{destination_id}/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
    summary="Оставить отзыв о направлении",
)
def add_destination_review(
    destination_id: int,
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")

    review = Review(
        destination_id=destination_id,
        user_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(review)
    db.flush()

    _recalc_destination_rating(db, destination_id)
    db.commit()
    db.refresh(review)
    return _serialize_review(review, user_name=current_user.full_name, user_avatar=current_user.avatar_url)


@router.patch(
    "/reviews/{review_id}",
    response_model=ReviewRead,
    summary="Редактировать собственный отзыв",
)
def update_own_review(
    review_id: int,
    patch: ReviewUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review = (
        db.query(Review)
        .options(joinedload(Review.destination), joinedload(Review.user))
        .filter(Review.id == review_id)
        .first()
    )
    if not review:
        raise HTTPException(status_code=404, detail="Отзыв не найден")

    if review.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы можете редактировать только собственные отзывы",
        )

    changes = patch.model_dump(exclude_unset=True)
    if "rating" in changes and changes["rating"] is not None:
        review.rating = changes["rating"]
    if "comment" in changes and changes["comment"] is not None:
        review.comment = changes["comment"]

    review.updated_at = datetime.now(timezone.utc)
    db.flush()
    _recalc_destination_rating(db, review.destination_id)
    db.commit()
    db.refresh(review)
    return _serialize_review(review, user_name=current_user.full_name, user_avatar=current_user.avatar_url)


@router.delete(
    "/reviews/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить собственный отзыв",
)
def delete_own_review(
    review_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Отзыв не найден")

    if review.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для удаления этого отзыва",
        )

    dest_id = review.destination_id
    db.delete(review)
    db.flush()
    _recalc_destination_rating(db, dest_id)
    db.commit()


@router.get("/favorites", response_model=list[DestinationRead], summary="Список избранных направлений (Wishlist)")
def get_favorites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    favs = (
        db.query(Favorite)
        .options(joinedload(Favorite.destination).joinedload(Destination.category))
        .filter(Favorite.user_id == current_user.id)
        .order_by(Favorite.created_at.desc())
        .all()
    )
    return [f.destination for f in favs if f.destination is not None]


@router.post("/favorites/{destination_id}", summary="Добавить или убрать направление из избранного")
def toggle_favorite(
    destination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dest = db.query(Destination).filter(Destination.id == destination_id).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Направление не найдено")

    existing = (
        db.query(Favorite)
        .filter(Favorite.user_id == current_user.id, Favorite.destination_id == destination_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"destination_id": destination_id, "is_favorite": False, "message": "Удалено из избранного"}

    fav = Favorite(user_id=current_user.id, destination_id=destination_id)
    db.add(fav)
    db.commit()
    return {"destination_id": destination_id, "is_favorite": True, "message": "Добавлено в избранное"}
