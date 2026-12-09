# System: S1–S6

Настоящие HTTP, `BookingService` и `PostgresBookingRepository`. Уведомления заменены spy, время задаётся управляемыми часами. Каждый тест создаёт свою схему `test_<uuid>`, применяет `db/schema.sql`, создаёт комнаты SQL и удаляет только собственную схему после выполнения. Проверяется и HTTP, и реальное состояние БД.


| Сценарий | Проверка |
| --- | --- |
| S1 | Создание -> получение/список -> отмена; запись сохранена |
| S2 | Отмена в момент начала запрещена |
| S3 | Пересечение отклоняется без второй записи |
| S4 | После отмены тот же интервал бронируется заново |
| S5 | Соприкасающиеся интервалы разрешены |
| S6 | Пересечение по времени в разных комнатах разрешено |

## Установка и запуск

Выполняйте команды из корня клонированного репозитория (Python 3.11+):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
```

Для System нужны запущенный Docker Desktop и отдельная тестовая PostgreSQL:

```powershell
docker compose --profile test up -d --wait test-db
$env:TEST_DATABASE_URL = "postgresql://booking:booking@localhost:5433/booking_test"
```

При изменённом `TEST_POSTGRES_PORT` исправьте порт и в `TEST_DATABASE_URL`.
Используйте только тестовую БД: учётной записи нужны права создания схем.
Обычная `DATABASE_URL` не читается. Недоступная БД считается ошибкой подготовки,
тесты не скрываются через skip. Контейнер app для запуска не требуется.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/system --collect-only -q
.\.venv\Scripts\python.exe -m pytest tests/system -q
```

На Linux/macOS вместо `.\.venv\Scripts\python.exe` используйте `.venv/bin/python`.
Все тесты отмечены маркером `system`. Время — 15 января 2030, смещение +03:00;
системные часы и sleep не используются. Даты сравниваются как моменты времени.