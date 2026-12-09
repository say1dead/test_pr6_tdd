# Сервис бронирования переговорных комнат

Практическая работа №6, вариант 1. Кочуров Сергей (say1dead), Кочкин Тарас (nebarrow), Каримов Максим (mak7im-05), Ерусалимцев Петр (alvinceu), Кононов Сергей (Sergey368340)

## Структура

```text
src/meeting_rooms/
  models.py          # Room, Booking, BookingStatus
  errors.py          # коды ошибок и HTTP-статусы
  ports.py           # хранилище, уведомления, часы, генератор ID
  rules.py           # сигнатуры бизнес-проверок, без реализации
  service.py         # четыре публичных метода-заглушки
  notifications.py   # контракт вызова и заглушка сериализации
  clock.py           # системные часы UTC
  postgres.py        # сигнатуры PostgreSQL-адаптера
  api/
    schemas.py       # транспортные DTO
    app.py           # HTTP-маршруты и сборка зависимостей
contracts/notification.schema.json  # контракт пяти полей уведомления
db/schema.sql                      # структурная схема БД
tests/unit, api, contract, system   # пустые каталоги для участников
docs/interfaces.md                 # соглашения для авторов тестов
Dockerfile, compose.yaml           # приложение, PostgreSQL и отдельная тестовая БД
```

## Установка и запуск

Python 3.11+; локальная проверка выполняется на Python 3.14.
Из корня проекта в PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m uvicorn meeting_rooms.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

На Linux/macOS используйте `.venv/bin/python` вместо
`.\.venv\Scripts\python.exe`. Дополнение `[test]` устанавливает инструменты
для будущих тестов; сами тесты оно не добавляет.

- Документация API: http://localhost:8000/docs.
- OpenAPI: http://localhost:8000/openapi.json.
- `GET /health`: HTTP 200, `{"status":"ok","stage":"scaffold"}`.

Импорт и создание приложения не открывают соединение с БД.
Проверка типов, обязательных полей, ID и часового пояса в HTTP — транспортная
инфраструктура.

## Docker и PostgreSQL

```powershell
docker compose up --build -d --wait app
```

Используются контейнеры `app` и `db` (PostgreSQL 17). Приложение ждёт
готовности БД. Таблицы создаются из `db/schema.sql` при первой инициализации
пустого тома. Это исходная структура, не система миграций.
В DDL нет проверок длительности, пересечений или переходов статуса.

Данные основной БД размещаются в volume `booking-data`. Обычная остановка
и пересоздание контейнера сохраняют его; `docker compose down -v` удаляет том.
**PostgreSQL CRUD пока является заглушкой:** сервис ещё не записывает туда брони.
В volume после инициализации находится только структурная схема без исходных записей.

Необязательные настройки портов и рабочего пояса показаны в `.env.example`.
Compose читает `.env`; Python автоматически этот файл не загружает.
Локальный API использует `DATABASE_URL`, по умолчанию
`postgresql://booking:booking@localhost:5432/booking`.
Рабочий пояс задаётся `BOOKING_TIMEZONE`, по умолчанию `Europe/Moscow`.

## Передача четырём участникам

| Участник | Работа | Каталог |
| --- | --- | --- |
| Кочуров Сергей | Каркас, реализация и рефакторинг | src/meeting_rooms |
| Кочкин Тарас | Unit U1–U6 | tests/unit |
| Каримов Максим | API A1–A6 | tests/api |
| Ерусалимцев Петр | Contract C1–C6 | tests/contract |
| Кононов Сергей | System S1–S6 | tests/system |

Публичные методы:

```python
create_booking(room_id, user_id, start_time, end_time) -> Booking
get_booking(booking_id) -> Booking
list_room_bookings(room_id) -> list[Booking]
cancel_booking(booking_id, user_id) -> Booking
```

Сигнатуры, HTTP-форматы, ошибки и точки подмены описаны в
[docs/interfaces.md](docs/interfaces.md); границы будущих тестов —
в [tests/README.md](tests/README.md). Фикстуры, spies, тестовые часы и
тестовые сценарии разрабатывают авторы соответствующих наборов.
