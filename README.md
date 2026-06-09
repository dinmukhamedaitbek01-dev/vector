# СОВД сайт с документами

## Локальный запуск

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run main.py --server.port 8506
```

## Запуск через Docker

```bash
docker compose up --build
```

Приложение будет доступно на http://localhost:8506

## Что добавлено
- Новая секция "Авиационные события (АС)" с полями АНВ, Район АС, Эксплуатант, Тип ВС, Система предупреждения.
- Секция "ПСО" с чекбоксами Неопределенный ВС, Тревога, Бедствие.
- Загрузка Word / PDF документов через Mongo GridFS.
- Страница "Документы" для скачивания загруженных файлов.
- Поддержка запуска через Docker и MongoDB контейнера.
