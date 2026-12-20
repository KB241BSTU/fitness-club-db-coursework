# Приложение для работы с базой данных фитнес-клуба

Курсовая работа по дисциплине «Базы данных». Приложение автоматизирует учёт клиентов, тренеров, тренировок, абонементов, посещений и пропусков фитнес-клуба.

## Технологии

- Python 3.12
- Flask 3.x
- SQLAlchemy 2.x + Flask-Migrate
- Flask-Login
- PostgreSQL 16
- Bootstrap 5 (CDN)
- Faker (генерация тестовых данных)
- reportlab (PDF-выгрузка)

## Роли

| Роль | Логин | Пароль | Доступ |
|------|-------|--------|--------|
| Администратор | admin | admin123 | всё, включая пользователей и резервное копирование |
| Менеджер | manager | manager123 | клиенты, тренеры, тренировки, залы, абонементы, посещения, пропуска |
| Клиент | email из БД | client123 | расписание, свой абонемент, свои посещения |

## Развёртывание

### 1. PostgreSQL

```bash
sudo systemctl start postgresql
sudo -u postgres psql
```

```sql
CREATE DATABASE fitness_club;
CREATE USER fitness_user WITH PASSWORD 'fitness_pass_2026';
GRANT ALL PRIVILEGES ON DATABASE fitness_club TO fitness_user;
\c fitness_club
GRANT ALL ON SCHEMA public TO fitness_user;
ALTER SCHEMA public OWNER TO fitness_user;
\q
```

### 2. Виртуальное окружение и зависимости

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Переменные окружения

Создай `.env`:

```env
FLASK_APP=run.py
FLASK_DEBUG=1
SECRET_KEY=change_me
DATABASE_URL=postgresql+psycopg2://fitness_user:fitness_pass_2026@localhost:5432/fitness_club
BACKUP_DB_USER=fitness_user
BACKUP_DB_PASSWORD=fitness_pass_2026
BACKUP_DB_NAME=fitness_club
BACKUP_DB_HOST=localhost
BACKUP_DIR=/home/alex/backups/fitness_club
```

### 4. Миграции

```bash
flask db upgrade
```

### 5. Тестовые данные

```bash
python scripts/generate_data.py
```

### 6. Запуск

```bash
flask run
```

Открой `http://127.0.0.1:5000`.

## Резервное копирование

Скрипт `scripts/backup.sh` создаёт дамп `pg_dump` в custom-формате, сохраняет в `BACKUP_DIR`, ведёт лог и ротацию (7 последних копий). Учётные данные берутся из `.env`.

Cron:

```cron
0 2 * * * /home/alex/projects/fitness_club/scripts/backup.sh
```

Восстановление:

```bash
createdb -h localhost -U fitness_user test_restore
pg_restore -h localhost -U fitness_user -d test_restore ~/backups/fitness_club/fitness_club_XXXX.dump
psql -h localhost -U fitness_user -d test_restore -c "SELECT COUNT(*) FROM client;"
dropdb -h localhost -U fitness_user test_restore
```

## Разграничение доступа в СУБД

- `fitness_user` — владелец схемы, используется для миграций и разработки
- `fitness_app` — учётная запись приложения с минимальными привилегиями (CRUD, без изменения схемы)
- `report_role` — только чтение для отчётов
- `admin_role` — полный доступ

## Структура репозитория

```text
app/
  __init__.py          фабрика приложения
  db.py                экземпляр sqlalchemy
  models/              ORM-модели
  routes/              blueprint-ы (auth, main, catalog, client, reports, import_data)
  templates/           шаблоны Jinja2
migrations/            миграции Flask-Migrate
scripts/
  backup.sh            резервное копирование
  audit_triggers.sql   триггеры аудита
  business_logic.sql   хранимые процедуры
  generate_data.py     генерация тестовых данных
config.py              конфигурация
run.py                 точка входа
requirements.txt       зависимости
```