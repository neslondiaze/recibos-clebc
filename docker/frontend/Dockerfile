# ============================================
# Multi-stage Dockerfile for Frontend (Production)
# ============================================

# ---- Build Stage ----
FROM node:20-alpine AS builder

WORKDIR /app

# Install build dependencies
RUN apk add --no-cache python3 make g++

# Copy package files
COPY frontend/package*.json ./

# Install dependencies (including dev for build)
RUN npm install --legacy-peer-deps

# Copy source code
COPY frontend/ .

# Build application
RUN npm run build

# ---- Production Stage ----
FROM nginx:alpine AS production

# Install runtime dependencies
RUN apk add --no-cache \
    curl \
    && rm -rf /var/cache/apk/*

# Create non-root user for nginx
RUN addgroup -g 10002 -S nginxuser && \
    adduser -S -D -H -u 10002 -h /var/cache/nginx -s /sbin/nologin -G nginxuser nginxuser

# Copy built assets from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf

# Create necessary directories and set permissions
RUN mkdir -p /var/cache/nginx/client_temp /var/cache/nginx/proxy_temp /var/cache/nginx/fastcgi_temp /var/cache/nginx/uwsgi_temp /var/cache/nginx/scgi_temp /var/run/nginx \
    && chown -R nginxuser:nginxuser /var/cache/nginx /var/run/nginx /usr/share/nginx/html /etc/nginx/conf.d

# Switch to non-root user
USER nginxuser

# Expose port
EXPOSE 5173

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5173/health || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]

# ---- Development Stage ----
FROM node:20-alpine AS development

WORKDIR /app

# Install dev dependencies
RUN apk add --no-cache python3 make g++

COPY frontend/package*.json ./
RUN npm install --legacy-peer-deps

COPY frontend/ .

EXPOSE 5173

# Force Vite to re-optimize deps on every startup (clears stale cache)
CMD ["sh", "-c", "rm -rf node_modules/.vite && npm run dev -- --host 0.0.0.0 --port 5173 --force"]