#!/bin/sh
# Certbot renewal script for nginx
# Runs via cron daily at 3 AM

set -e

DOMAIN="${DOMAIN:-recibos.clebc.gob.ve}"
EMAIL="${CERTBOT_EMAIL:-admin@recibos.clebc.gob.ve}"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

log "Starting certbot renewal check for ${DOMAIN}"

# Check if certificates exist
if [ ! -f "/etc/nginx/ssl/live/${DOMAIN}/fullchain.pem" ]; then
    log "No existing certificates found, attempting initial issuance..."
    certbot certonly \
        --webroot \
        --webroot-path=/var/www/certbot \
        --email "${EMAIL}" \
        --agree-tos \
        --no-eff-email \
        --force-renewal \
        -d "${DOMAIN}" \
        --non-interactive || {
        log "Initial certificate issuance failed"
        exit 1
    }
else
    log "Attempting renewal..."
    certbot renew \
        --webroot \
        --webroot-path=/var/www/certbot \
        --non-interactive \
        --quiet || {
        log "Certificate renewal failed"
        exit 1
    }
fi

# Reload nginx if certificates were renewed
if [ $? -eq 0 ]; then
    log "Certificates verified/renewed successfully, reloading nginx..."
    nginx -s reload
    log "Nginx reloaded successfully"
fi

# Update timestamp for monitoring
date +%s > /var/www/certbot/last_renewal_timestamp

log "Certbot renewal process completed"