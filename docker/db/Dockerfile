FROM alpine:latest

# Instalar sqlite3
RUN apk add --no-cache sqlite

# Directorio de datos
VOLUME /data

# Healthcheck
HEALTHCHECK --interval=10s --timeout=5s --start-period=5s --retries=5 \
    CMD sqlite3 /data/recibos.db "SELECT 1" || exit 1

# Mantener contenedor corriendo
CMD ["tail", "-f", "/dev/null"]