#!/bin/sh
set -e

# Fix permissions for data directory (runs as root before switching to appuser)
if [ "$(id -u)" = "0" ]; then
    mkdir -p /data
    chown -R appuser:appuser /data
fi

# Run database migrations
echo "Running database migrations..."
cd /app
/opt/venv/bin/alembic -c /app/alembic.ini upgrade head

# Execute the main command
exec "$@"