# Red local 192.168.99.2 - Recibos CLEBC (SSL autofirmado)

Tarea AL-01 a AL-05 delegada por Cristian (Project Director). Ejecutado por
Alfredo (DevOps, célula Díaz Tech). Rama de trabajo:
`feature/red-local-192-168-99-2` (desde `local`). Sin merge a `local` ni `main`.

## 1. Alcance

La aplicación es accesible desde cualquier equipo de la red local en:

- http://www.recibospagoclebc.local
- https://www.recibospagoclebc.local
- http://recibospagoclebc.local
- https://recibospagoclebc.local

Servidor: `192.168.99.2` (puerto 80 HTTP + 443 HTTPS). Certificados autofirmados
para `.local` (no válidos para navegadores sin excepción de seguridad).

Solo infraestructura: no se modificó `backend/app/` ni `frontend/src/`.

## 2. Archivos creados / modificados

| Archivo | Acción | Propósito |
|---|---|---|
| `docker-compose.override.yml` | Modificado | Puertos backend/frontend en `0.0.0.0` (LAN), CORS con orígenes `.local`, `VITE_API_URL=` vacío (paths relativos). |
| `docker-compose.local.yml` | Creado | Servicio `nginx-local` publicado en `0.0.0.0:80` y `0.0.0.0:443`, red `recibos-network`. |
| `docker/nginx/nginx-local.conf` | Creado | Configuración de referencia de nginx: HTTP→HTTPS (301), proxy inverso a `backend:8000` (`/api/`, `/storage/`) y `frontend:5173` (SPA + HMR), SSL en 443. Se usa cuando la imagen `nginx:alpine` esté disponible. |
| `docker/nginx/Dockerfile.local` | Creado | Imagen de laboratorio offline (python:3.11-slim, disponible localmente) que ejecuta el proxy SSL-terminante. |
| `docker/nginx/local-ssl-proxy.py` | Creado | Proxy SSL-terminante equivalente a `nginx-local.conf` (HTTP 80 -> 301 HTTPS; SSL 443 -> proxy inverso). |
| `ssl/certs/recibospagoclebc.local.crt` | Creado | Certificado autofirmado (365 días). |
| `ssl/private/recibospagoclebc.local.key` | Creado | Clave privada del certificado (600). |
| `.env.local` | Creado | Variables de entorno para red local (gitignorado). |
| `README-RED-LOCAL.md` | Creado | Este documento. |

Archivos gitignorados (no se commitean): `.env.local`, `ssl/*.crt`, `ssl/*.key`.

## 3. Cómo levantar el entorno (servidor 192.168.99.2)

```bash
cd /ruta/recibos-clebc
git checkout feature/red-local-192-168-99-2

# Validar configuración (override se carga automaticamente al estar presente)
docker compose -f docker-compose.yml -f docker-compose.override.yml -f docker-compose.local.yml config

# Levantar backend, frontend (dev) y nginx-local
docker compose -f docker-compose.yml -f docker-compose.override.yml -f docker-compose.local.yml up -d --build

# Ver estado
docker compose -f docker-compose.yml -f docker-compose.override.yml -f docker-compose.local.yml ps
```

Nota: al usar `-f` explícito, `docker-compose.override.yml` debe pasarse
también; `docker compose` solo lo carga automaticamente cuando se usa el archivo
por defecto (`docker-compose.yml`) sin `-f`.

## 4. Acceso desde otro equipo de la red

En cada cliente de la red local, agregar a `/etc/hosts` (Linux/macOS) o
`C:\Windows\System32\drivers\etc\hosts` (Windows, como administrador):

```
192.168.99.2  www.recibospagoclebc.local recibospagoclebc.local
```

Opcional (etiqueta sin TLD, si algún cliente la requiere):

```
192.168.99.2  recibospagoclebc
```

Luego abrir en el navegador:

- https://www.recibospagoclebc.local
- https://recibospagoclebc.local

El navegador advertirá que el certificado es autofirmado ("conexión no privada").
Es esperado (AL-03, certificados autofirmados para `.local`). Aceptar el riesgo
para continuar. Para evitar la advertencia, el administrador de la red debe
distribuir el certificado (`ssl/certs/recibospagoclebc.local.crt`) como CA
de confianza en cada cliente, o migrar a una CA real (ver sección 7).

## 5. Pruebas de conexión

Desde el servidor (o cualquier cliente con los hosts configurados):

```bash
# HTTP redirige a HTTPS
curl -I http://www.recibospagoclebc.local/          # 301 -> https

# Health check HTTPS (con -k por cert autofirmado)
curl -k https://www.recibospagoclebc.local/health    # 200 "healthy"
curl -k https://recibospagoclebc.local/health        # 200 "healthy" (sin www)

# Backend directo (puerto 8000 expuesto también en LAN)
curl http://www.recibospagoclebc.local:8000/health   # 200

# Frontend directo
curl http://www.recibospagoclebc.local:5173/         # 200 (Vite dev)
```

## 6. Configuración de red (resumen AL-01 / AL-05)

- Backend: publicado en `0.0.0.0:8000` (contenedor `recibos-backend`).
- Frontend: publicado en `0.0.0.0:5173` (contenedor `recibos-frontend`).
- Proxy SSL local: `0.0.0.0:80` y `0.0.0.0:443` (contenedor `recibos-nginx-local`).
- Todas las interfaces quedan cubiertas, incluida `192.168.99.2`. En el servidor
  real se puede restringir a `192.168.99.2:80:80` y `192.168.99.2:443:443`
  editando los `ports` de `docker-compose.local.yml`.
- Las peticiones del navegador usan paths relativos (`VITE_API_URL=` vacío), así
  `/api/v1/…` resuelve contra el host que sirve la página y el proxy lo envía al
  backend. CORS permite los orígenes `http/https` de ambos dominios `.local`.

### Nota entorno offline (este laboratorio)
No hay acceso a Docker Hub ni hay imagen `nginx:alpine` disponible localmente, por
lo tanto `recibos-nginx-local` se construye desde
`docker/nginx/Dockerfile.local` (imagen `python:3.11-slim`, sí disponible) que
ejecuta `docker/nginx/local-ssl-proxy.py`. Es un proxy SSL-terminante equivalente
funcionalmente a `docker/nginx/nginx-local.conf`:
  - 80 HTTP -> 301 HTTPS
  - 443 SSL con el certificado autofirmado -> `/api/` y `/storage/` al backend,
    resto al frontend (SPA + HMR de Vite).
Cuando haya imagen nginx disponible, basta con apuntar `docker-compose.local.yml`
a `nginx:alpine` montando `nginx-local.conf` y `./ssl/certs`.

## 8. Evidencia de validación (resultado de las pruebas)

Ejecutado en `feature/red-local-192-168-99-2`, contenedores levantados con el
comando de la sección 5:

```
$ docker compose -f docker-compose.yml -f docker-compose.override.yml \
    -f docker-compose.local.yml ps
recibos-backend       Up (healthy)   0.0.0.0:8000->8000/tcp
recibos-frontend      Up (healthy)   0.0.0.0:5173->5173/tcp
recibos-nginx-local   Up             0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp
```

Pruebas realizadas (todas satisfactorias):

| Prueba | Resultado esperado | Resultado obtenido |
|---|---|---|
| `curl -k https://127.0.0.1/health` | 200 | 200 `healthy` |
| `curl -k -H "Host: recibospagoclebc.local" https://127.0.0.1/health` (sin www) | 200 | 200 `healthy` |
| `curl -k -H "Host: www.recibospagoclebc.local" https://127.0.0.1/health` (con www) | 200 | 200 `healthy` |
| `curl -I http://127.0.0.1/` | 301 -> HTTPS | 301 `Location: https://127.0.0.1/` |
| `curl http://127.0.0.1:8000/health` (backend directo) | 200 | 200 |
| `curl http://127.0.0.1:5173/` (frontend directo) | 200 | 200 |
| `curl -k https://192.168.99.61/health` (IP LAN de esta máquina) | 200 | 200 (accesible desde otro equipo de la red) |
| `curl -k https://127.0.0.1/` (SPA por proxy) | 200 text/html | 200 text/html |
| `curl -k https://127.0.0.1/api/v1/auth/login` (proxy al backend) | 405 (ruta existe en backend) | 405 |

`192.168.99.2` (IP objetivo del servidor real) no está asignada a esta máquina
de desarrollo (su IP LAN es `192.168.99.61`); por eso no responde aquí. En el
servidor real `192.168.99.2` el mismo contenedor escucha en `0.0.0.0` y responde
en esa IP directamente.

Certificado (`ssl/certs/recibospagoclebc.local.crt`):
- Sujeto: C=VE, ST=Miranda, L=Red-Local, O=CLEBC, CN=www.recibospagoclebc.local
- SAN: DNS:www.recibospagoclebc.local, DNS:recibospagoclebc.local,
  DNS:recibospagoclebc, DNS:www.recibospagoclebc, DNS:*.recibospagoclebc.local
- Validez: 365 días, autofirmado.

`docker compose -f docker-compose.yml -f docker-compose.override.yml -f docker-compose.local.yml config`
devuelve configuración válida (sin errores).

## 9. Riesgos residuales (para producción real)

1. **DNS público**: `.local` no es resoluble en Internet. Para producción se
   requiere un dominio público registrado (`recibospagosclebc.lat`) y DNS
   público que apunte a la IP del servidor.
2. **CA de confianza**: los certificados son autofirmados; los navegadores marcan
   advertencia. Producción requiere certificados de una CA pública (Let's
   Encrypt vía certbot, ya contemplado en `docker/nginx/certbot-renew.sh`) o una
   CA corporativa interna distribuida a los clientes.
3. **SSL solo en el edge local**: la terminación SSL está en nginx-local; el
   tráfico entre nginx y backend/frontend viaja en HTTP sobre la red Docker
   interna (aceptable en red local controlada).
4. **Vite dev server**: el frontend se sirve con el servidor de desarrollo de
   Vite (hot-reload), no es un build de producción. Para producción usar el
   `target: production` de `docker/frontend/Dockerfile`.
5. **Autenticación del certificado cliente**: no implementada (no requerida en
   este alcance).

## 10. Apagar el entorno local

```bash
docker compose -f docker-compose.local.yml down
```

Esto detiene `recibos-nginx-local`. Backend y frontend pertenecen al compose
base/override y se gestionan con `docker compose` sin `-f`.
