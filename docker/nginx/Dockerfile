# ============================================
# Multi-stage Dockerfile for Nginx (Production)
# ============================================

# ---- Build Stage: Generate DH params and prepare config ----
FROM alpine:3.20 AS builder

# Install tools for certificate generation
RUN apk add --no-cache openssl curl

# Generate DH parameters for stronger SSL (takes time, done at build)
RUN openssl dhparam -out /etc/nginx/dhparam.pem 2048

# ---- Production Stage ----
FROM nginx:alpine AS production

# Install runtime dependencies
RUN apk add --no-cache \
    logrotate \
    curl \
    openssl \
    certbot \
    certbot-nginx \
    && rm -rf /var/cache/apk/*

# Create non-root user for nginx
RUN addgroup -g 10003 -S nginxuser && \
    adduser -S -D -H -u 10003 -h /var/cache/nginx -s /sbin/nologin -G nginxuser nginxuser

# Copy nginx configuration
COPY docker/nginx/nginx.conf /etc/nginx/nginx.conf
COPY docker/nginx/logrotate.conf /etc/logrotate.d/nginx

# Copy DH params from builder
COPY --from=builder /etc/nginx/dhparam.pem /etc/nginx/dhparam.pem

# Create SSL directory
RUN mkdir -p /etc/nginx/ssl /var/www/certbot

# Copy certbot renewal script
COPY docker/nginx/certbot-renew.sh /usr/local/bin/certbot-renew.sh
RUN chmod +x /usr/local/bin/certbot-renew.sh

# Create necessary directories and set permissions
RUN mkdir -p \
    /var/cache/nginx/client_temp \
    /var/cache/nginx/proxy_temp \
    /var/cache/nginx/fastcgi_temp \
    /var/cache/nginx/uwsgi_temp \
    /var/cache/nginx/scgi_temp \
    /var/run/nginx \
    /var/log/nginx \
    && chown -R nginxuser:nginxuser \
    /var/cache/nginx \
    /var/run/nginx \
    /var/log/nginx \
    /etc/nginx/conf.d \
    /etc/nginx/ssl \
    /var/www/certbot \
    /usr/local/bin/certbot-renew.sh

# Configure cron for logrotate and certbot renewal
RUN echo "0 * * * * /usr/sbin/logrotate /etc/logrotate.d/nginx --state /var/lib/logrotate/status" > /etc/crontabs/nginxuser && \
    echo "0 3 * * * /usr/local/bin/certbot-renew.sh >> /var/log/certbot-renewal.log 2>&1" >> /etc/crontabs/nginxuser

# Switch to non-root user
USER nginxuser

# Expose ports
EXPOSE 80 443

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost/health || exit 1

# Start nginx and cron
CMD crond && nginx -g "daemon off;"

# ---- Development Stage ----
FROM nginx:alpine AS development

RUN apk add --no-cache openssl

# Generate self-signed certificate for development
RUN mkdir -p /etc/nginx/ssl && \
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/nginx/ssl/key.pem \
    -out /etc/nginx/ssl/cert.pem \
    -subj "/C=VE/ST=Cojedes/L=SanCarlos/O=CLEBC/OU=IT/CN=localhost"

COPY docker/nginx/nginx.conf /etc/nginx/nginx.conf
COPY docker/nginx/logrotate.conf /etc/logrotate.d/nginx

EXPOSE 80 443

CMD nginx -g "daemon off;"