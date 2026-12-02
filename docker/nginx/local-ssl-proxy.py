#!/usr/bin/env python3
# ============================================================================
# Proxy SSL-terminante para red local - Recibos CLEBC (solo laboratorio offline)
# Rama: feature/red-local-192-168-99-2  (DevOps - AL-02 / AL-03)
#
# Equivalente funcional de docker/nginx/nginx-local.conf mientras la imagen
# nginx:alpine no esté disponible (sin acceso a Docker Hub en este entorno).
#
#  - Puerto 80 (HTTP): redireccion 301 a https://$host$request_uri
#  - Puerto 443 (HTTPS): terminacion SSL con certificado autofirmado para
#    *.recibospagoclebc.local y proxy inverso:
#        /api/       y /storage/ -> http://backend:8000   (Docker DNS)
#        todo lo demas           -> http://frontend:5173  (Vite dev + HMR)
# ============================================================================

import os
import socket
import ssl
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CERT_FILE = os.environ.get("SSL_CERT_PATH", "/etc/nginx/ssl/recibospagoclebc.local.crt")
KEY_FILE = os.environ.get("SSL_KEY_PATH", "/etc/nginx/ssl/recibospagoclebc.local.key")

BACKEND = ("backend", 8000)    # nombres de servicio de Docker (recibos-network)
FRONTEND = ("frontend", 5173)

BLOCKED_PREFIXES = ("/.git", "/.env", "/.htaccess", "/htpasswd")
BLOCKED_SUFFIXES = (".sql", ".sqlite", ".sqlite3", ".db", ".bak", ".backup")


def upstream_for(path):
    if path.startswith("/api/") or path.startswith("/storage/"):
        return BACKEND
    return FRONTEND


def blocked(path):
    low = path.lower()
    return any(low.startswith(p) for p in BLOCKED_PREFIXES) or low.endswith(BLOCKED_SUFFIXES)


def relay(src, dst, stop):
    """Relea bytes bidireccional entre dos sockets hasta que uno se cierre."""
    try:
        while not stop.is_set():
            try:
                data = src.recv(65536)
            except OSError:
                break
            if not data:
                break
            try:
                dst.sendall(data)
            except OSError:
                break
    finally:
        stop.set()
        for sock in (src, dst):
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass


def tunnel(client, upstream):
    stop = threading.Event()
    t1 = threading.Thread(target=relay, args=(client, upstream, stop), daemon=True)
    t2 = threading.Thread(target=relay, args=(upstream, client, stop), daemon=True)
    t1.start()
    t2.start()
    t1.join()
    t2.join()


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - - %s\n" % (self.client_address[0], (fmt % args)))

    def _send_raw(self, status_line, headers, body):
        self.wfile.write((status_line + "\r\n").encode())
        for k, v in headers:
            self.wfile.write(("%s: %s\r\n" % (k, v)).encode())
        self.wfile.write(b"\r\n")
        if body:
            self.wfile.write(body)

    def _error(self, code, message):
        body = ("<html><body><h1>%d %s</h1></body></html>" % (code, message)).encode()
        self._send_raw(
            "HTTP/1.1 %d %s" % (code, message),
            [("Content-Type", "text/html"),
             ("Content-Length", str(len(body))),
             ("Connection", "close")],
            body,
        )

    def _forward(self):
        path = self.path

        if blocked(path):
            self._error(404, "Not Found")
            return

        # Puerto 80 (texto plano): redireccion a HTTPS
        if not getattr(self.server, "tls_active", False):
            host = self.headers.get("Host", "www.recibospagoclebc.local").split(":")[0]
            location = "https://%s%s" % (host, path)
            body = ("<html><body>Moviendo permanentemente a <a href=\"%s\">%s</a></body></html>"
                    % (location, location)).encode()
            self._send_raw(
                "HTTP/1.1 301 Moved Permanently",
                [("Location", location),
                 ("Content-Type", "text/html"),
                 ("Content-Length", str(len(body))),
                 ("Connection", "close")],
                body,
            )
            return

        # Puerto 443 (SSL): health check directo sin tocar backend
        if path == "/health":
            body = b"healthy\n"
            self._send_raw(
                "HTTP/1.1 200 OK",
                [("Content-Type", "text/plain"),
                 ("Content-Length", str(len(body))),
                 ("Connection", "close")],
                body,
            )
            return

        # Elegir upstream segun el path y resolver via DNS de Docker
        upstream_host, upstream_port = upstream_for(path)
        try:
            addr = socket.getaddrinfo(upstream_host, upstream_port,
                                      socket.AF_UNSPEC, socket.SOCK_STREAM)[0][4][0]
        except socket.gaierror:
            self._error(502, "Upstream DNS resolution failed")
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length else b""

        try:
            upstream = socket.create_connection((addr, upstream_port), timeout=10)
        except OSError as exc:
            self._error(502, "Upstream unreachable: %s" % exc)
            return

        # Reenviar solicitud al upstream
        # Vite dev server rechaza Host headers que no sean localhost/127.0.0.1
        # (403 Invalid host header), por eso se fuerza ese Host al frontend.
        request = "%s %s HTTP/1.1\r\n" % (self.command, path)
        if (upstream_host, upstream_port) == FRONTEND:
            request += "Host: localhost:5173\r\n"
        else:
            request += "Host: %s:%d\r\n" % (upstream_host, upstream_port)
        for key, value in self.headers.items():
            key_l = key.lower()
            if key_l in ("host", "connection", "keep-alive", "proxy-connection",
                         "transfer-encoding", "content-length"):
                continue
            request += "%s: %s\r\n" % (key, value)
        client_ip = self.client_address[0] if self.client_address else "0.0.0.0"
        request += "X-Real-IP: %s\r\n" % client_ip
        request += "X-Forwarded-For: %s\r\n" % client_ip
        request += "X-Forwarded-Proto: https\r\n"
        request += "Content-Length: %d\r\n\r\n" % len(body)
        try:
            upstream.sendall(request.encode() + body)
        except OSError:
            try:
                upstream.close()
            except OSError:
                pass
            self._error(502, "Upstream send failed")
            return

        is_upgrade = self.headers.get("Upgrade", "").lower() == "websocket"
        if is_upgrade:
            # WebSocket (HMR de Vite): releo bidireccional hasta el cierre
            tunnel(self.connection, upstream)
            self.wfile = None
            self.rfile = None
            return

        # Respuesta HTTP normal: reenviar bytes crudos del upstream
        upstream.settimeout(30)
        data = b""
        try:
            while True:
                chunk = upstream.recv(65536)
                if not chunk:
                    break
                data += chunk
        except socket.timeout:
            pass
        finally:
            try:
                upstream.close()
            except OSError:
                pass

        try:
            self.wfile.write(data)
            self.wfile.flush()
        except OSError:
            pass

    do_GET = _forward
    do_POST = _forward
    do_PUT = _forward
    do_DELETE = _forward
    do_PATCH = _forward
    do_HEAD = _forward
    do_OPTIONS = _forward


def main():
    # Servidor HTTP puro (puerto 80): redireccion a HTTPS
    httpd_http = ThreadingHTTPServer(("0.0.0.0", 80), ProxyHandler)
    httpd_http.tls_active = False

    # Servidor HTTPS (puerto 443): terminacion SSL
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(CERT_FILE, KEY_FILE)
    httpd_https = ThreadingHTTPServer(("0.0.0.0", 443), ProxyHandler)
    httpd_https.socket = ctx.wrap_socket(httpd_https.socket, server_side=True)
    httpd_https.tls_active = True

    threading.Thread(target=httpd_http.serve_forever, daemon=True).start()
    print("recibos-nginx-local: escuchando en 0.0.0.0:80 (HTTP -> HTTPS) y "
          "0.0.0.0:443 (SSL, certificado autofirmado para *.recibospagoclebc.local)",
          flush=True)
    httpd_https.serve_forever()


if __name__ == "__main__":
    main()
