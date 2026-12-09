# Практическая работа 6 — TDD

Вариант 1: сервис бронирования переговорных комнат. **Практическая группа 3.**

## Группа и участники

| Участник | GitHub | Часть работы |
| --- | --- | --- |
| Кочуров Сергей | [say1dead](https://github.com/say1dead) | Каркас, реализация сервиса, интеграция |
| Кочкин Тарас | [nebarrow](https://github.com/nebarrow) | Unit-тесты U1–U6 |
| Каримов Максим | [mak7im-05](https://github.com/mak7im-05) | API-тесты A1–A6 |
| Ерусалимцев Петр | [alvinceu](https://github.com/alvinceu) | Contract-тесты C1–C6 |
| Кононов Сергей | [Sergey368340](https://github.com/Sergey368340) | System-тесты S1–S6 |

## Что реализовано

Сервис предоставляет HTTP API для создания бронирования, получения по идентификатору, просмотра бронирований комнаты и отмены. Данные хранятся в PostgreSQL, основная БД использует постоянный Docker volume `booking-data`.

Бизнес-правила:

- Начало раньше окончания; длительность от 30 минут до 2 часов включительно.
- Весь интервал лежит в одном местном дне с 08:00 до 20:00. Рабочий часовой пояс по умолчанию — `Europe/Moscow`.
- ACTIVE-брони одной комнаты не пересекаются; соприкосновение интервалов разрешено.
- Новая бронь получает статус ACTIVE. Отменить можно только свою будущую ACTIVE-бронь.
- Отмена сохраняет запись со статусом CANCELLED; отменённый интервал можно забронировать снова.
- После сохранения новой брони один раз вызывается Notification Service с полями `userId`, `bookingId`, `roomId`, `startTime`, `endTime`.

Описание требований к операциям, ошибок и интерфейсов: [docs/interfaces.md](docs/interfaces.md). Контракт уведомления: [contracts/notification.schema.json](contracts/notification.schema.json). Исходный учебный PDF/DOCX в текущий репозиторий не включён. Упоминания заглушек в `docs/interfaces.md` относятся к первоначальному каркасу.

Хранилище, уведомления, текущее время и генератор идентификаторов передаются в сервис через зависимости. Это позволяет независимо разрабатывать четыре уровня тестов.

## Запуск

Окружение: Python 3.11+ (локально и в CI проверен Python 3.14), FastAPI 0.165.2, Pydantic 2.14.4, Psycopg 3.3.10, pytest 9.2.0 при последней проверке; PostgreSQL 17, Docker Desktop с Docker Compose. Зависимости указаны в [pyproject.toml](pyproject.toml).

Команды ниже выполняются из корня репозитория в PowerShell. Активация виртуального окружения не требуется. На Linux/macOS вместо `.\.venv\Scripts\python.exe` используйте `.venv/bin/python`; переменные окружения задавайте синтаксисом своей оболочки.

### Установка зависимостей

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
```

### Запуск приложения

```powershell
docker compose up --build -d --wait app
```

API: <http://localhost:8000/docs>, OpenAPI: <http://localhost:8000/openapi.json>, проверка доступности: <http://localhost:8000/health>. `/health` проверяет доступность процесса; ответ всё ещё содержит служебное поле `stage: scaffold`.

Для запуска Python-приложения локально с PostgreSQL в Docker:

```powershell
docker compose up -d --wait db
$env:DATABASE_URL = "postgresql://booking:booking@localhost:5432/booking"
$env:BOOKING_TIMEZONE = "Europe/Moscow"
.\.venv\Scripts\python.exe -m uvicorn meeting_rooms.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

Выберите один из двух способов запуска приложения, чтобы не занимать порт 8000 дважды. При первоначальном запуске БД создаётся схема без комнат. Пример добавления комнаты:

```powershell
docker compose exec db psql -U booking -d booking -c "INSERT INTO rooms (room_id, name) VALUES ('R1', 'Meeting room 1') ON CONFLICT (room_id) DO NOTHING;"
```

Для успешного создания бронирований вне тестов также нужен настроенный адаптер уведомлений — см. ограничения ниже.

### Запуск всех обязательных тестов

Запустите Docker Desktop, затем выполните:

```powershell
$env:TEST_POSTGRES_PORT = "5434"
docker compose --profile test up -d --wait test-db
$env:TEST_DATABASE_URL = "postgresql://booking:booking@localhost:5434/booking_test"
.\.venv\Scripts\python.exe -m pytest -v
```

Ожидаемый результат текущей версии: **34 passed** — 14 Unit, 8 API, 6 Contract и 6 System. Шесть сценариев Unit и API дают больше проверок за счёт параметризации.

В примере выбран порт 5434, поскольку на машине разработки 5433 занят контейнером другого проекта. По умолчанию Compose использует 5433. При выборе другого свободного порта одновременно измените `TEST_POSTGRES_PORT` и порт в `TEST_DATABASE_URL`. Переменные `$env:` действуют в текущем PowerShell; в новом терминале задайте их заново.

Для System-тестов используется отдельная БД `booking_test`. Каждый тест создаёт и удаляет собственную схему, применяет [db/schema.sql](db/schema.sql) и проверяет реальные записи PostgreSQL. Контейнер приложения для тестов не требуется. Unit, API и Contract не требуют запущенной БД.

Другие настройки Compose показаны в [.env.example](.env.example). Compose читает `.env`, Python-приложение автоматически его не загружает.

## Тесты

| Уровень | Где находятся | Команда запуска в PowerShell | Что проверяют |
| --- | --- | --- | --- |
| Unit, U1–U6 | [tests/unit](tests/unit) | `.\.venv\Scripts\python.exe -m pytest tests/unit -v` | Порядок дат, владельца, границы длительности и рабочего времени; 14 проверок |
| API, A1–A6 | [tests/api](tests/api) | `.\.venv\Scripts\python.exe -m pytest tests/api -v` | HTTP-статусы и JSON, создание, получение, список, отмену, конфликт и повторную отмену; 8 проверок |
| Contract, C1–C6 | [tests/contract](tests/contract) | `.\.venv\Scripts\python.exe -m pytest tests/contract -v` | Схему пяти полей уведомления, идентификаторы, ISO-время со смещением, соответствие брони, количество вызовов; 6 проверок |
| System, S1–S6 | [tests/system](tests/system) | `.\.venv\Scripts\python.exe -m pytest tests/system -v` | Полный цикл через HTTP и настоящую PostgreSQL, запрет отмены в момент начала, пересечения, повторное бронирование после отмены и независимость комнат; 6 проверок |

Перед отдельным запуском System выполните настройку тестовой БД из предыдущего раздела. Время в тестах управляемое, уведомления подменены mock/spy. API-тесты дополнительно подменяют хранилище; System используют настоящий PostgreSQL-адаптер.

### Результаты запуска

Полный запуск четырёх наборов в терминале VS Code: **34 passed**.

![Результаты запуска всех 34 тестов в VS Code](tests_result.png)

## Пулл-реквесты и TDD

PR перечислены в порядке появления первой реализации соответствующей части: каркас -> System -> API -> Contract -> Unit. Тесты разрабатывались параллельно, поэтому номера PR и порядок их слияния отличаются. Все пять PR слиты в `main`; история тестов и реализации сохранена.

| PR | Что сделано | Пример TDD-цикла |
| --- | --- | --- |
| [#1 — каркас](https://github.com/say1dead/test_pr6_tdd/pull/1) | Модели, интерфейсы, HTTP-маршруты, заглушки, Docker и CI | Подготовка до Red: [316c976](https://github.com/say1dead/test_pr6_tdd/commit/316c976bdb528d28e94449aac96c242e1779f2d3). Сам по себе каркас не является Green |
| [#2 — System](https://github.com/say1dead/test_pr6_tdd/pull/2) | S1–S6, жизненный цикл брони, PostgreSQL и транзакции | [Red: c8d5a40](https://github.com/say1dead/test_pr6_tdd/commit/c8d5a40cca978b9d8f30e3a07701c0e1ee6ddfa0) -> [Green: 989b023](https://github.com/say1dead/test_pr6_tdd/commit/989b02371324bfa5e27c479b28db68dc0c20d363). Отдельный Refactor-коммит не выделялся |
| [#5 — API](https://github.com/say1dead/test_pr6_tdd/pull/5) | A1–A6, публичные операции, ошибки и побочные эффекты | [Red: de8c8f2](https://github.com/say1dead/test_pr6_tdd/commit/de8c8f23d4746ffb72d99ab4a36d02261d31f944) -> [Green: 8ae5f1e](https://github.com/say1dead/test_pr6_tdd/commit/8ae5f1e98a3034f00ebdfd9f87363aa47c8e0429). Отдельный Refactor-коммит не выделялся |
| [#3 — Contract](https://github.com/say1dead/test_pr6_tdd/pull/3) | C1–C6, данные и вызов Notification Service | [Red: 36d5f20](https://github.com/say1dead/test_pr6_tdd/commit/36d5f20e559d24d8696a85cf07c71a28ba94b0b1) -> [Green: 115d599](https://github.com/say1dead/test_pr6_tdd/commit/115d59980d723afa58d3fa93ade5e5361bed84be). Отдельный Refactor-коммит не выделялся |
| [#4 — Unit](https://github.com/say1dead/test_pr6_tdd/pull/4) | U1–U6, проверки времени, длительности и владельца | [Red: 582b847](https://github.com/say1dead/test_pr6_tdd/commit/582b847f425aa9e200997202bc8d85dde125c078) -> [Green: b28ecf7](https://github.com/say1dead/test_pr6_tdd/commit/b28ecf7e4c4e52d1e159556326216a6d5e758230). Отдельный Refactor-коммит не выделялся |

Red-ссылки ведут на состояния веток с тестами до реализации; Green-ссылки — на реализацию, после которой соответствующий набор проходил. Отсутствие отдельного Refactor-коммита указано явно: искусственные этапы в историю не добавлялись.

После объединения веток [5c32142](https://github.com/say1dead/test_pr6_tdd/commit/5c321425b8184d734eb5a6050a414084b362d912) исправил ошибку разрешения конфликтов, удалил дубли и подключил Unit-валидаторы к созданию брони. Это интеграционное исправление, включающее изменение поведения, поэтому оно не обозначено как чистый Refactor.

Итоговый коммит проверенной реализации: [`5c321425b8184d734eb5a6050a414084b362d912`](https://github.com/say1dead/test_pr6_tdd/commit/5c321425b8184d734eb5a6050a414084b362d912). Изменение этого README оформляется отдельно и не меняет указанный хеш реализации.

### Граф коммитов

История коммитов с тестами, реализацией и объединением веток в `main`.

![Граф коммитов и слияния веток проекта](graph_commit.png)

## CI/CD и ограничения

**CI:** GitHub Actions, workflow [Booking tests](.github/workflows/tests.yml). Запускается при PR в `main`, push в `main` и вручную. Unit, API и Contract выполняются отдельными заданиями, System — с PostgreSQL 17. Автоматический деплой не настроен.

[Успешный запуск всех четырёх наборов](https://github.com/say1dead/test_pr6_tdd/actions/runs/48335949352) относится к коммиту `5c321425b8184d734eb5a6050a414084b362d912`. Локальный полный запуск на этой реализации также дал **34 passed**.

Известные ограничения:

- Адаптер `UnconfiguredNotificationService`, используемый обычной фабрикой приложения, выбрасывает `NotImplementedError`. При создании брони через стандартный запуск запись уже сохранена, но ответ будет HTTP 501. Для успешного создания нужно внедрить реализацию `NotificationService` через `BookingService` и `create_app(service)`. Реальная доставка сообщений заданием не требуется; в тестах внедрён mock/spy.
- Комнаты добавляются через хранилище или SQL; отдельного HTTP API для их создания нет. Стартовая схема не содержит комнат.
- Описания заглушек в `docs/interfaces.md` и метаданных OpenAPI, а также поле `stage` в `/health` остались от каркаса. Состояние реализации и команды запуска приведены в этом README.
