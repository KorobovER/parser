# AGENTS.md — правила проекта

## Описание

Парсеры организаций (ЖКХ/недвижимость) для городов Новосибирск и Томск.

- **Активный парсер** — `src/rusprofile/` (RusProfile, расширенный поиск,
  Selenium). Точка входа: `scripts/run_rusprofile.py`.
- **Legacy** — `legacy/parser.py` (старый парсер mingkh.ru, не трогать
  без необходимости).

## Структура

```
src/rusprofile/     пакет парсера
  settings.py       все настройки и константы (фильтры, паузы, пути)
  models.py         OrgRecord + чистые функции разбора (тестируются)
  browser.py        запуск Chrome, jclick, обработка капчи
  filters.py        установка фильтров регион/ОКВЭД
  listing.py        пагинация выдачи и разбор карточек списка
  card.py           обход карточек организаций (телефон/email)
  export.py         сборка DataFrame и запись xlsx
  pipeline.py       оркестрация main()
scripts/            точки входа
tests/              pytest-тесты чистой логики (без браузера)
output/             результаты xlsx + rusprofile_links.txt (чекпоинт)
chrome_profile/     постоянный профиль Chrome (авторизация RusProfile)
```

## Команды (Windows, из корня проекта)

```powershell
# установка зависимостей
venv\Scripts\pip.exe install -r requirements.txt

# запуск парсера RusProfile
venv\Scripts\python.exe scripts\run_rusprofile.py

# тесты
venv\Scripts\python.exe -m pytest -q

# проверка синтаксиса пакета
venv\Scripts\python.exe -m compileall -q src
```

## Правила для агента

1. **Никаких HTTP-запросов к rusprofile.ru** — сайт обрывает TLS для
   небраузерных клиентов. Только Selenium + реальный Chrome.
2. **Не отключай и не упрощай анти-детект опции** в `browser.init_driver`
   и не удаляй постоянный профиль `chrome_profile` — в нём авторизация
   с тарифом «Эксперт» (без него контакты замаскированы).
3. Не коммить: `chrome_profile/`, `output/`, `venv/` — в `.gitignore`.
4. Новые selenium-функции — в `browser.py`/`listing.py`/`card.py`;
   чистую логику (regex, разбор строк, подготовка данных) выносить
   в `models.py`/`export.py` и покрывать тестами — тесты не должны
   требовать браузер.
5. Селекторы RusProfile хрупки: у них два варианта вёрстки (модальные
   фильтры и aside-панель, нумерованная пагинация .to-page). При смене
   разметки — сначала сохрани `driver.page_source` в файл и разберись,
   потом правь селекторы. Коды чекбоксов: `tree-region-<код>`,
   `tree-okved-<код>`; ОКВЭД надёжнее выбирать по тексту подписи.
6. Паузы `DELAY_*` не уменьшать — при агрессивном обходе сайт выдаёт
   капчу и может заблокировать IP.
7. Результаты писать только в `output/` через `export.save_xlsx`.
8. Стиль: код и комментарии — на русском там, где это уже принято
   (принты прогресса, docstrings), идентификаторы — на английском.
