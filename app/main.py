from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import STATIC_DIR
from app.database import Base, SessionLocal, engine
from app.routers import auth, cart, destinations, orders, pages, reviews, support
from app.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SkyPath — Платформа выбора туристических направлений и планирования путешествий",
    description=(
        "Веб-приложение для подбора туристических направлений, проектирования индивидуальных маршрутов "
        "и онлайн-бронирования туров."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(auth.router)
app.include_router(destinations.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(reviews.router)
app.include_router(support.router)
app.include_router(pages.router)


@app.get("/api/health", tags=["Система"], summary="Проверка работоспособности сервиса")
def health_check():
    return {
        "status": "healthy",
        "service": "SkyPath Travel Platform",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
    }
