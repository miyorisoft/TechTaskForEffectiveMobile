# EM Auth — Auth + RBAC Backend

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql)
![License](https://img.shields.io/badge/license-MIT-green)

Тестовое задание Effective Mobile.

---

## 1. Описание

Написал backend с собственной JWT-аутентификацией и ролевой моделью доступа
(RBAC) поверх FastAPI / SQLAlchemy async / PostgreSQL. Никаких готовых auth-пакетов
типа `fastapi-users` или `dj-rest-auth` — всё руками, чтобы видеть что именно
происходит с токеном на каждом шаге.

Взял FastAPI, а не Django: для маленького сервиса проще контролировать что
происходит с токенами и middleware, чем бороться с настройками `dj-rest-auth`,
плюс async «из коробки» — `asyncpg` + SQLAlchemy 2.0 без танцев с greenlet'ами.

Что внутри:

- `/auth/*` — регистрация, логин, logout (stateless), смена пароля
- `Role × BusinessElement → AccessRule` — 7 булевых флагов (`read`, `read_all`,
  `create`, `update`, `update_all`, `delete`, `delete_all`) на пару «роль /
  сущность». Сама проверка — фабрика `require_permission(element, action)`,
  которая возвращает FastAPI Depends.
- `/admin/rules` — CRUD над правилами (нужно собственное право `rules.*`)
- `/products`, `/orders`, `/shops` — стабы без БД, они тут чтобы проверить что
  RBAC реально режет доступ роли

Слои:

```text
routers/  → services/  → repositories/  → models/
schemas/   (Pydantic v2 DTO)
core/      (config, security, dependencies)
db/        (engine, AsyncSessionLocal, seed)
```

Стек:

- Python 3.11, FastAPI 0.115, Uvicorn
- SQLAlchemy 2.0 (async, `Mapped` / `mapped_column`), `asyncpg`
- Alembic (async env)
- Pydantic v2 + `pydantic-settings`
- `passlib[bcrypt]`, `python-jose[cryptography]`
- pytest + `httpx` AsyncClient
- Docker / docker-compose

---

## 2. Схема БД

```mermaid
erDiagram
    ROLES ||--o{ USERS : "has"
    ROLES ||--o{ ACCESS_RULES : "grants"
    BUSINESS_ELEMENTS ||--o{ ACCESS_RULES : "controlled by"

    ROLES {
        uuid id PK
        string name "unique: admin/manager/user/guest"
        string description
    }

    BUSINESS_ELEMENTS {
        uuid id PK
        string name "unique: users/products/orders/shops/rules"
        string description
    }

    ACCESS_RULES {
        uuid id PK
        uuid role_id FK
        uuid element_id FK
        bool read
        bool read_all
        bool create
        bool update
        bool update_all
        bool delete
        bool delete_all
    }

    USERS {
        uuid id PK
        string first_name
        string last_name
        string patronymic "nullable"
        string email "unique, indexed"
        string hashed_password
        bool is_active "default true"
        uuid role_id FK
        datetime created_at "timezone-aware"
    }
```

Ключевые ограничения:

- `users.email` — `UNIQUE` + индекс.
- `access_rules` — `UNIQUE (role_id, element_id)` (имя констрейнта
  `uq_access_rule_role_element`).
- `users.role_id` → `roles.id` `ON DELETE RESTRICT` (нельзя удалить роль, которой
  кто-то владеет).
- `access_rules.role_id` / `access_rules.element_id` → `ON DELETE CASCADE`.
- Все PK — `UUID` через `sqlalchemy.Uuid` (нативный UUID в Postgres,
  `CHAR(32)` в SQLite — поэтому те же модели работают в тестах).

---

## 3. RBAC архитектура

### 3.1 Сущности

- **Role** — именованная роль (`admin`, `manager`, `user`, `guest`).
- **BusinessElement** — именованная сущность системы, на которую можно выдавать
  права (`users`, `products`, `orders`, `shops`, `rules`).
- **AccessRule** — конкретное разрешение для пары `(role, element)`. 7 булевых
  полей-«действий»:

  | действие     | смысл                                                  |
  | ------------ | ------------------------------------------------------ |
  | `read`       | читать свои записи                                     |
  | `read_all`   | читать чужие записи                                    |
  | `create`     | создавать                                              |
  | `update`     | редактировать свои записи                              |
  | `update_all` | редактировать любые записи                             |
  | `delete`     | удалять свои записи                                    |
  | `delete_all` | удалять любые записи                                   |

### 3.2 Проверка прав

В роутере:

```python
@router.get(
    "/products",
    dependencies=[Depends(require_permission("products", "read"))],
)
async def list_products(): ...
```

`require_permission(element, action)` — **фабрика**, возвращает Depends-функцию.
Внутри:

1. `get_current_user` → достаёт `User` из JWT (`401` если токен битый / юзер
   удалён / `is_active=False`).
2. `AccessService.check(user, element, action)`:
   - JOIN `access_rules` × `business_elements` по `role_id = user.role_id` и
     `business_elements.name = element`;
   - правила нет → `False` (**deny-by-default**);
   - правило есть → возвращает `getattr(rule, action)`.
3. `False` → `HTTPException(403, "Permission denied: '<action>' on '<element>'")`.

`action` валидируется по whitelist (`PERMISSION_FIELDS`) — защита от опечатки.

### 3.3 Дефолтная политика (из `seed.py`)

| Роль / элемент | users | products                             | orders                               | shops | rules |
| -------------- | ----- | ------------------------------------ | ------------------------------------ | ----- | ----- |
| **admin**      | all   | all                                  | all                                  | all   | all   |
| **manager**    | -     | read, read_all, create, update       | read, read_all, create, update       | -     | -     |
| **user**       | -     | read                                 | read                                 | -     | -     |
| **guest**      | -     | read                                 | -                                    | -     | -     |

«all» = все 7 флагов = `True`. Пустая ячейка = правила нет → доступ запрещён.

---

## 4. Запуск

### Через Docker (рекомендованный путь)

```bash
docker compose up --build
```

При старте контейнер `app` запускает [`entrypoint.sh`](entrypoint.sh):

1. `alembic upgrade head` — применяет миграции;
2. `python -m app.db.seed` — идемпотентно создаёт роли / элементы / правила / тестовых юзеров;
3. `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

API будет доступен на http://localhost:8000, Swagger UI на
http://localhost:8000/docs.

### Локально (без Docker)

```bash
python -m venv .venv
.venv\Scripts\activate           # Windows
# source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
cp .env.example .env             # отредактировать DATABASE_URL если нужно
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

### Тесты

```bash
pytest
```

Тесты используют SQLite + `aiosqlite` (in-file DB в `tests/_test_em_auth.db`,
удаляется автоматически), Postgres для прогона не нужен.

---

## 5. Тестовые данные (после seed)

| Email              | Пароль       | Роль    |
| ------------------ | ------------ | ------- |
| `admin@test.com`   | `Admin1234!` | admin   |
| `manager@test.com` | `Manager1!`  | manager |
| `user@test.com`    | `User1234!`  | user    |

Чтобы получить JWT:

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@test.com", "password": "Admin1234!"}'
```

И затем дёргать защищённые эндпоинты с заголовком
`Authorization: Bearer <access_token>`.

---

## 6. Эндпоинты

| Метод  | Путь                     | Доступ                                  | Описание                                                    |
| ------ | ------------------------ | --------------------------------------- | ----------------------------------------------------------- |
| POST   | `/auth/register`         | публичный                               | Регистрация (роль `user` по умолчанию). 400 при дубле email |
| POST   | `/auth/login`            | публичный                               | JSON `{email, password}` → `{access_token, token_type}`     |
| POST   | `/auth/logout`           | `Bearer`                                | Stateless 200 `{"detail": "Logged out"}`                    |
| GET    | `/users/me`              | `Bearer`                                | Профиль текущего пользователя                               |
| PATCH  | `/users/me`              | `Bearer`                                | Обновить `first_name` / `last_name` / `patronymic` / `email` |
| PATCH  | `/users/me/password`     | `Bearer`                                | Смена пароля (проверка старого + полиси на новый)           |
| DELETE | `/users/me`              | `Bearer`                                | Soft-delete: `is_active=False` + 200                        |
| GET    | `/admin/rules`           | `rules.read_all`                        | Список всех `AccessRule`                                    |
| POST   | `/admin/rules`           | `rules.create`                          | Upsert правила для `(role_id, element_id)`                  |
| PATCH  | `/admin/rules/{rule_id}` | `rules.update_all`                      | Частичное обновление булевых полей правила                  |
| GET    | `/products`              | `products.read`                         | Mock-список товаров                                         |
| POST   | `/products`              | `products.create`                       | Mock-создание товара                                        |
| GET    | `/orders`                | `orders.read`                           | Mock-список заказов                                         |
| GET    | `/shops`                 | `shops.read`                            | Mock-список магазинов                                       |
| GET    | `/health`                | публичный                               | `{"status": "ok"}` для health-check                         |

Полная интерактивная документация: **http://localhost:8000/docs**.

---

## Структура проекта

```
em_auth/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py          # Settings (pydantic-settings)
│   │   ├── security.py        # bcrypt hash/verify, JWT create/decode
│   │   └── dependencies.py    # get_db, get_current_user, require_permission
│   ├── db/
│   │   ├── base.py            # Base, engine, AsyncSessionLocal
│   │   └── seed.py            # Идемпотентный seed
│   ├── models/                # SQLAlchemy 2.0 ORM
│   ├── schemas/               # Pydantic v2
│   ├── repositories/          # Async CRUD
│   ├── services/              # Бизнес-логика
│   └── routers/               # FastAPI роутеры
├── alembic/
│   ├── env.py                 # async env
│   └── versions/0001_initial.py
├── tests/
│   ├── conftest.py            # SQLite override + seed
│   └── test_auth.py           # 6 тестов
├── docker-compose.yml
├── Dockerfile
├── entrypoint.sh
├── alembic.ini
├── pytest.ini
├── requirements.txt
├── .env.example
└── README.md
```
