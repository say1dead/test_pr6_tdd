## Данные

`Room(room_id: str, name: str)` и `Booking` — неизменяемые dataclass.
Booking содержит `booking_id`, `room_id`, `user_id`, `start_time`,
`end_time`, `status`. Статус задаётся явно: `ACTIVE` или `CANCELLED`.
Конструкторы не проверяют правила бронирования.

Идентификаторы — непрозрачные непустые строки с непробельными символами.
Допустимы R1, U1, B1 и строковый UUID; UUID не обязателен.
В Python время — aware datetime. В JSON — ISO 8601 со смещением, например
`2030-01-15T10:00:00+03:00`; UTC `Z` допустим.
Числовые Unix timestamps не принимаются HTTP DTO.
Моменты времени сравниваются независимо от написания смещения.
TIMESTAMPTZ не сохраняет исходное текстовое смещение.

Рабочие часы оцениваются в `BookingService.timezone`, по умолчанию Europe/Moscow.
Интервал должен лежать в одном местном дне с 08:00 до 20:00 включительно.
Длительность 30–120 минут включительно. Создание только будущих броней
исходным заданием не требуется; будущим должно быть бронирование для отмены.

## Сервис и зависимости

```python
from meeting_rooms.service import BookingService

BookingService(repository, notifications, clock, *,
               id_factory=new_booking_id, booking_timezone="Europe/Moscow")

create_booking(room_id: str, user_id: str,
               start_time: datetime, end_time: datetime) -> Booking
get_booking(booking_id: str) -> Booking
list_room_bookings(room_id: str) -> list[Booking]
cancel_booking(booking_id: str, user_id: str) -> Booking
```

Все методы синхронные. Сейчас каждый выбрасывает NotImplementedError.

Целевое поведение создания: существующая комната, корректные границы,
длительность и рабочее время, отсутствие пересечения ACTIVE в этой комнате,
сохранение ACTIVE, затем один вызов уведомления. Интервалы полуоткрытые
[start, end): соприкосновение разрешено. CANCELLED не мешает новой брони.
При бизнес-отказе записи не меняются и уведомления не вызываются.

Получение возвращает любой сохранённый статус или NOT_FOUND.
Список содержит оба статуса только запрошенной комнаты; для существующей
пустой комнаты — [], для неизвестной — ROOM_NOT_FOUND. Порядок не гарантирован.

Отмена проверяет наличие брони, владельца, статус ACTIVE и строго now < start.
При успехе сохраняет CANCELLED с прежними ID, датами и владельцем, возвращает
изменённую запись. Удаления и вызова уведомления при отмене нет.

`Clock.now() -> datetime` возвращает aware-время. SystemClock реализован
как инфраструктурный адаптер UTC. Тестовые часы должны реализовывать этот
протокол и позволять менять время без sleep и изменения времени ОС.
`IdFactory = Callable[[], str]` позволяет задавать воспроизводимые ID.
По умолчанию используется строковый UUID.

## Проверки для Unit

Импорт: `meeting_rooms.rules`. Все функции сейчас выбрасывают NotImplementedError.

```python
validate_time_interval(start_time, end_time) -> None
validate_booking_duration(start_time, end_time) -> None
validate_working_hours(start_time, end_time, *, timezone) -> None
validate_booking_owner(booking, user_id) -> None
validate_cancellation(booking, user_id, *, now) -> None
intervals_overlap(first_start, first_end, second_start, second_end) -> bool
```

Целевая валидация возвращает None при успехе и BookingError при нарушении.
Проверка владельца не проверяет статус или время. Полная проверка отмены
проверяет владельца, ACTIVE, время — в этом порядке.
Для проверки длительности и рабочего времени входной интервал корректен;
все даты aware. intervals_overlap принимает корректные интервалы и возвращает
False при соприкосновении границ.

| Граница | Сценарии DOCX |
| --- | --- |
| validate_time_interval | U1 |
| validate_booking_owner | U2 |
| validate_booking_duration | U3, U4 |
| validate_working_hours | U5, U6 |
| create_booking, get_booking, cancel_booking, list_room_bookings | A1–A6 |
| NotificationService и данные уведомления | C1–C6 |
| Настоящие сервис, HTTP и PostgreSQL | S1–S6 |

## Хранилище

Импорт: `meeting_rooms.ports.BookingRepository`.

```python
transaction() -> AbstractContextManager[None]
add_room(room: Room) -> None
get_room(room_id: str) -> Room | None
add_booking(booking: Booking) -> None
get_booking(booking_id: str) -> Booking | None
list_room_bookings(room_id: str) -> list[Booking]
update_booking(booking: Booking) -> None
```

Репозиторий возвращает доменные модели, отсутствие объекта обозначается None.
Его список включает оба статуса и возвращает [] при отсутствии записей.
В будущем транзакция должна обеспечивать атомарность проверки конфликта и
сохранения, а также проверки и сохранения отмены, с откатом при исключении.
Хранилище не отправляет уведомлений и не проверяет бизнес-правила.

`PostgresBookingRepository(dsn: str, *, schema: str = "public")`
пока сохраняет только настройки. Все семь методов — заглушки.
Будущая реализация обязана учитывать schema во всех запросах с безопасными
SQL-идентификаторами. Это позволяет изолировать System-сценарии отдельными схемами.
Конструктор и фабрика HTTP-приложения не подключаются к БД.

## Notification Service

Импорт: `meeting_rooms.ports.NotificationService, BookingCreatedPayload`.
Интерфейс: `send_booking_created(payload: BookingCreatedPayload) -> None`.
Аргумент — обычный dict ровно с пятью строковыми полями:

```json
{
  "userId": "U1",
  "bookingId": "B1",
  "roomId": "R1",
  "startTime": "2030-01-15T10:00:00+03:00",
  "endTime": "2030-01-15T11:00:00+03:00"
}
```

Контракт — `contracts/notification.schema.json`, Draft 2020-12.
При проверке format: date-time нужен jsonschema.FormatChecker().
Соотношение начала/окончания и совпадение данных с бронью проверяются отдельно:
JSON Schema эти связи не выражает.

`serialize_booking_notification(booking: Booking) -> BookingCreatedPayload`
из meeting_rooms.notifications — заглушка. Адаптер по умолчанию
UnconfiguredNotificationService тоже выбрасывает NotImplementedError:
реальной отправки сообщений нет. Для тестов внедряется реализация протокола
или mock. Один вызов ожидается только после успешного сохранения при создании;
при отказе, чтении, списке и отмене вызовов нет. Доставка и повторы при сбое
внешнего сервиса исходными сценариями не определены.

## HTTP

`create_app(service: BookingService | None = None) -> FastAPI` в
meeting_rooms.api.app создаёт отдельное приложение. Внедрённый service полностью
определяет зависимости. Также доступна подмена через
`app.dependency_overrides[get_service]`. По умолчанию используются
PostgresBookingRepository, SystemClock и UnconfiguredNotificationService.
Настройки: DATABASE_URL и BOOKING_TIMEZONE из окружения.

| Операция | Метод и путь | Тело | Целевой успех |
| --- | --- | --- | --- |
| Создать | POST /bookings | roomId, userId, startTime, endTime | 201, Booking |
| Получить | GET /bookings/{booking_id} | нет | 200, Booking |
| Список | GET /rooms/{room_id}/bookings | нет | 200, массив Booking |
| Отменить | POST /bookings/{booking_id}/cancel | userId | 200, Booking |

JSON-ответ Booking содержит bookingId, roomId, userId, startTime, endTime, status.
CamelCase — каноническая форма JSON; DTO также принимают Python-имена snake_case.
userId в отмене обозначает инициатора; механизм аутентификации не входит в задание.
Комнаты готовятся через хранилище/SQL, публичных операций управления комнатами нет.

Ошибка: `{"error":{"code":"NOT_FOUND","message":"..."}}`.
Проверять следует error.code и HTTP-статус; текст message диагностический.

| Код | HTTP |
| --- | --- |
| INVALID_REQUEST | 422 |
| INVALID_TIME_INTERVAL | 422 |
| INVALID_BOOKING_DURATION | 422 |
| OUTSIDE_WORKING_HOURS | 422 |
| ROOM_NOT_FOUND | 404 |
| NOT_FOUND | 404 |
| BOOKING_CONFLICT | 409 |
| FORBIDDEN | 403 |
| BOOKING_NOT_ACTIVE | 409 |
| BOOKING_ALREADY_STARTED | 409 |
| NOT_IMPLEMENTED | 501 |