# 🛡️ Telegram Moderation Bot (aiogram + удалённый PostgreSQL)

Бот для модерации групповых чатов в Telegram. Удаляет сообщения по фильтрам
(запрещённые слова, ссылки/инвайты), пишет журнал в **удалённую** PostgreSQL
и в локальный файл логов.

## Стек

- Python 3.12
- [aiogram 3.13](https://docs.aiogram.dev/)
- asyncpg (TLS поддерживается)
- pydantic-settings
- Docker / docker-compose

## Структура проекта

```
moderation_bot/
├── bot/
│   ├── main.py                  # entry point: python -m bot.main
│   ├── config.py                # настройки из .env через pydantic-settings
│   ├── logger.py                # настройка logging (файл + stdout, ротация)
│   ├── database.py              # asyncpg-пул к удалённой БД, схема, helpers
│   ├── filters/
│   │   ├── bad_words.py         # фильтр запрещённых слов
│   │   └── spam.py              # фильтр ссылок / инвайтов
│   ├── handlers/
│   │   ├── commands.py          # /start, /help, /stats
│   │   ├── messages.py          # удаление сообщений по фильтрам
│   │   └── errors.py            # глобальный обработчик ошибок
│   ├── middlewares/
│   │   └── logging_mw.py        # логирование всех входящих сообщений
│   └── utils/
│       └── badwords.py          # список запрещённых слов
├── logs/                        # ротируемые файлы логов (монтируется в контейнер)
├── .env.example
├── requirements.txt
├── init.sql                     # схема БД для ручного наката на удалённый сервер
├── Dockerfile
└── docker-compose.yml           # один сервис: bot
```

## Быстрый старт

1. Получите токен у [@BotFather](https://t.me/BotFather).

2. Подготовьте **удалённый PostgreSQL** (Yandex Cloud / Supabase / Neon /
   AWS RDS / собственный сервер — что угодно). Бот сам создаст таблицу
   `moderation_logs` при первом подключении, но если у пользователя нет прав
   `CREATE TABLE`, накатите вручную:

   ```bash
   psql "postgresql://user:pass@host:5432/db?sslmode=require" -f init.sql
   ```

3. Скопируйте `.env.example` в `.env` и заполните реальными значениями:

   ```bash
   cp .env.example .env
   ```

   Обязательные переменные:
   - `BOT_TOKEN` — токен от BotFather;
   - `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`,
     `POSTGRES_PASSWORD` — параметры удалённой БД;
   - `POSTGRES_SSL` — режим TLS. Для большинства облачных провайдеров — `require`.

   Опциональные:
   - `ADMIN_IDS` — Telegram user-id через запятую, кому доступна `/stats`;
   - `LOG_LEVEL`, `LOG_FILE`.

4. Запустите:

   ```bash
   docker-compose up --build
   ```

   Контейнер `modbot` подключится к удалённому PostgreSQL, при необходимости
   создаст таблицу `moderation_logs` и начнёт polling Telegram API.

5. Добавьте бота в групповой чат и выдайте права администратора с правом
   удалять сообщения.

## Режимы SSL

Значение `POSTGRES_SSL` пробрасывается напрямую в `asyncpg.create_pool(ssl=...)`:

| значение      | когда использовать                                          |
|---------------|--------------------------------------------------------------|
| `disable`     | БД без TLS (например, в той же приватной сети)              |
| `prefer`      | по умолчанию — пытается TLS, fallback на plain               |
| `require`     | обязательный TLS без проверки сертификата (большинство облаков) |
| `verify-ca`   | TLS + проверка CA                                            |
| `verify-full` | TLS + полная проверка hostname (production-grade)            |

Если у вас собственный CA — смонтируйте его в контейнер и используйте
`verify-ca` / `verify-full` (тогда понадобится небольшая правка в
`bot/database.py`, где собирать `ssl.SSLContext` вручную).

## Подключение через сеть

В `docker-compose.yml` нет сервиса БД — бот соединяется наружу. Если ваш
удалённый PostgreSQL доступен только по приватному hostname (например,
во внутренней сети VPC), раскомментируйте блок `extra_hosts` в
`docker-compose.yml` или поднимите контейнер с `network_mode: host`.

## Логирование

- **Файл:** `./logs/bot.log` (ротация 5×5 МБ).
- **БД:** таблица `moderation_logs` со столбцом `action`:
  - `message_received` — входящее сообщение в группе;
  - `message_deleted`  — удалённое сообщение (с причиной);
  - `error`            — ошибка (не смог удалить, исключение в хендлере и т.п.).

## Полезные SQL-запросы

```sql
-- топ нарушителей за неделю
SELECT username, COUNT(*) AS deletions
FROM moderation_logs
WHERE action = 'message_deleted'
  AND created_at > now() - interval '7 days'
GROUP BY username
ORDER BY deletions DESC
LIMIT 10;

-- последние удаления в чате
SELECT created_at, username, reason, message_text
FROM moderation_logs
WHERE chat_id = -100123456789 AND action = 'message_deleted'
ORDER BY created_at DESC
LIMIT 20;
```

## Как добавить свой фильтр

1. Создайте файл в `bot/filters/`, унаследуйте `aiogram.filters.Filter`.
2. Реализуйте `async def __call__(self, message: Message) -> bool | dict`.
3. Зарегистрируйте обработчик в `bot/handlers/messages.py`:

   ```python
   @router.message(_GROUP_CHAT, MyFilter())
   async def handle_my_filter(message: Message, ...):
       await _delete_and_log(message, reason="my reason")
   ```

## Локальный запуск без Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export $(grep -v '^#' .env | xargs)
python -m bot.main
```
