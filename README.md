# SkyPath — Платформа выбора туристических направлений и планирования путешествий

Веб-приложение для подбора туристических направлений, проектирования индивидуальных маршрутов и онлайн-бронирования туров (курсовой проект по дисциплине «Веб-программирование», вариант № 5).

## Технологический стек
- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **База данных и ORM:** SQLite, SQLAlchemy 2.0
- **Валидация данных:** Pydantic v2
- **Безопасность:** OAuth2 + JWT (`python-jose`), хеширование паролей (`bcrypt`)
- **Frontend:** Jinja2 Templates, HTML5, CSS3, JavaScript (Fetch API)

## Инструкция по запуску

1. Клонируйте репозиторий и перейдите в директорию проекта:
   ```bash
   git clone https://github.com/ErsultanRiko/skypath-travel-planner.git
   cd skypath-travel-planner

2. Создание и активация виртуального окружения
Windows (PowerShell):

PowerShell
   ```bash
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
Windows (Командная строка CMD):
   ```bash
python -m venv venv
venv\Scripts\activate.bat
```

Linux / macOS:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
4. Установка зависимостей
   ```bash
   pip install -r requirements.txt
   ```
5. Запуск веб-сервера
   ```bash
   uvicorn app.main:app --reload
   ```
