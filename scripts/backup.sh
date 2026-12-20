#!/bin/bash
# резервное копирование бд фитнес-клуба
# переменные берутся из .env, пароль не хранится в скрипте
set -a
source /home/alex/projects/fitness_club/.env
set +a

BACKUP_DIR="${BACKUP_DIR:-/home/alex/backups/fitness_club}"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/fitness_club_$DATE.dump"
LOG_FILE="$BACKUP_DIR/backup.log"

mkdir -p "$BACKUP_DIR"

# дамп в custom-формате
PGPASSWORD="$BACKUP_DB_PASSWORD" pg_dump \
    -h "$BACKUP_DB_HOST" \
    -U "$BACKUP_DB_USER" \
    -F c \
    -f "$BACKUP_FILE" \
    "$BACKUP_DB_NAME" 2>> "$LOG_FILE"

if [ $? -eq 0 ]; then
    echo "$(date +"%Y-%m-%d %H:%M:%S") OK: $BACKUP_FILE" >> "$LOG_FILE"
    # ротация: оставить 7 последних
    ls -t "$BACKUP_DIR"/fitness_club_*.dump | tail -n +8 | xargs -r rm --
else
    echo "$(date +"%Y-%m-%d %H:%M:%S") FAIL" >> "$LOG_FILE"
fi

# передача на удалённый узел по scp (если настроен)
REMOTE_USER="backup"
REMOTE_HOST="192.168.1.100"
REMOTE_DIR="/backups/fitness_club"

if [ $? -eq 0 ] && [ -n "$REMOTE_HOST" ]; then
    scp -q "$BACKUP_FILE" "$REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR/" 2>> "$LOG_FILE"
    if [ $? -eq 0 ]; then
        echo "$(date +"%Y-%m-%d %H:%M:%S") SCP OK" >> "$LOG_FILE"
    else
        echo "$(date +"%Y-%m-%d %H:%M:%S") SCP FAIL" >> "$LOG_FILE"
    fi
fi