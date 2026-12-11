# Правила проекта parser

Основной источник правил и описание архитектуры — `AGENTS.md` в корне
репозитория. Кратко:

- Парсер RusProfile: `src/rusprofile/`, вход `scripts/run_rusprofile.py`.
- Тесты: `venv\Scripts\python.exe -m pytest -q` (pytest.ini: pythonpath=src).
- К rusprofile.ru — только Selenium/Chrome, requests заблокирован сайтом.
- `chrome_profile/` хранит авторизацию «Эксперт» — не удалять, не коммитить.
- Чистая логика в `models.py`/`export.py`, selenium в `browser/`+`listing`+`card`.
