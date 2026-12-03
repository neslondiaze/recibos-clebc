# Configuración DNS para Entorno Interno (192.168.99.0/24)

## Resumen

La aplicación Recibos CLEBC en entorno interno responde a **3 dominios internos** que resuelven a **192.168.99.2**:

| Dominio | Descripción |
|---------|-------------|
| `www.recibopagosclebc.local` | Dominio principal con www |
| `recibopagosclebc.local` | Dominio principal sin www |
| `recibospagosclebc` | Dominio sin TLD (etiqueta simple) |

## Opción 1: /etc/hosts (Recomendado para redes pequeñas)

En **cada cliente** de la red 192.168.99.0/24, agregar al archivo `/etc/hosts`:

### Linux / macOS
```bash
sudo tee -a /etc/hosts << 'EOF'
# Recibos CLEBC - Entorno Interno
192.168.99.2 www.recibopagosclebc.local recibopagosclebc.local recibospagosclebc
EOF
```

### Windows (PowerShell como Administrador)
```powershell
Add-Content C:\Windows\System32\drivers\etc\hosts "192.168.99.2 www.recibopagosclebc.local recibopagosclebc.local recibospagosclebc"
```

### Verificación
```bash
# Probar resolución
ping www.recibopagosclebc.local
ping recibopagosclebc.local
ping recibospagosclebc

# Probar HTTPS (ignorando certificado autofirmado)
curl -k https://www.recibopagosclebc.local/health
curl -k https://recibopagosclebc.local/health
curl -k https://recibospagosclebc/health
```

---

## Opción 2: DNS Interno (dnsmasq / Pi-hole / Unbound)

Si la red tiene un servidor DNS interno (router, Pi-hole, dnsmasq, Windows DNS, etc.):

### dnsmasq (ej. en router OpenWrt, Raspberry Pi, etc.)
```bash
# /etc/dnsmasq.d/recibos-clebc.conf
address=/www.recibopagosclebc.local/192.168.99.2
address=/recibopagosclebc.local/192.168.99.2
address=/recibospagosclebc/192.168.99.2

# Reiniciar
systemctl restart dnsmasq
```

### Pi-hole (Interfaz web)
1. Local DNS → Add custom DNS entry
2. Agregar tres entradas:
   - `www.recibopagosclebc.local` → `192.168.99.2`
   - `recibopagosclebc.local` → `192.168.99.2`
   - `recibospagosclebc` → `192.168.99.2`

### Unbound
```yaml
# /etc/unbound/unbound.conf.d/recibos-clebc.conf
local-zone: "recibopagosclebc.local." static
local-data: "www.recibopagosclebc.local. IN A 192.168.99.2"
local-data: "recibopagosclebc.local. IN A 192.168.99.2"
local-data: "recibospagosclebc. IN A 192.168.99.2"
```

### Windows Server DNS
```powershell
Add-DnsServerResourceRecordA -ZoneName "recibopagosclebc.local" -Name "www" -IPv4Address "192.168.99.2"
Add-DnsServerResourceRecordA -ZoneName "recibopagosclebc.local" -Name "@" -IPv4Address "192.168.99.2"
# Para recibospagosclebc (sin TLD), crear zona "recibospagosclebc" con registro @
```

---

## Opción 3: systemd-resolved (Linux moderno)

```bash
# Crear drop-in para resolved
sudo mkdir -p /etc/systemd/resolved.conf.d
sudo tee /etc/systemd/resolved.conf.d/recibos-clebc.conf << 'EOF'
[Resolve]
Domains=~recibopagosclebc.local ~recibospagosclebc
DNS=192.168.99.2
DNSOverTLS=no
EOF

# Para dominios locales, usar /etc/hosts o dnsmasq en el servidor
# systemd-resolved no sirve zonas .local por defecto (mDNS)
sudo systemctl restart systemd-resolved
```

> **Nota:** `.local` es reservado para mDNS (Avahi/Bonjour). Si hay conflictos, usar Opción 1 o 2.

---

## Certificados SSL Autofirmados

Los certificados se generan con `scripts/generate-ssl-internal.sh` e incluyen **SAN (Subject Alternative Name)** para:

- `DNS:www.recibopagosclebc.local`
- `DNS:recibopagosclebc.local`
- `DNS:recibospagosclebc`
- `IP:192.168.99.2`

### Confiar en el certificado (evitar avisos de navegador)

#### Linux (Chrome/Chromium/Firefox)
```bash
# Copiar certificado a autoridades de confianza
sudo cp ssl/internal/certs/internal.crt /usr/local/share/ca-certificates/recibos-clebc-internal.crt
sudo update-ca-certificates

# Firefox usa su propio almacén (certutil)
# Ver: https://wiki.mozilla.org/CA:AddRootToFirefox
```

#### Windows
```powershell
# Importar a "Trusted Root Certification Authorities"
Import-Certificate -FilePath "ssl\internal\certs\internal.crt" -CertStoreLocation Cert:\LocalMachine\Root
```

#### macOS
```bash
sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ssl/internal/certs/internal.crt
```

---

## Verificación Completa

```bash
# 1. DNS resuelve correctamente
dig +short www.recibopagosclebc.local @192.168.99.2
dig +short recibopagosclebc.local @192.168.99.2
dig +short recibospagosclebc @192.168.99.2

# 2. HTTPS responde con certificado válido (SAN)
openssl s_client -connect www.recibopagosclebc.local:443 -servername www.recibopagosclebc.local </dev/null 2>/dev/null | openssl x509 -noout -text | grep -A1 "Subject Alternative Name"

# 3. Health check
curl -k https://www.recibopagosclebc.local/health
curl -k https://recibopagosclebc.local/health
curl -k https://recibospagosclebc/health

# 4. Frontend carga
curl -k -I https://www.recibopagosclebc.local/
```

---

## Firewall (UFW) - Solo Red Interna

El script `scripts/setup-firewall-internal.sh` configura:

```bash
# Solo 192.168.99.0/24 puede acceder a puertos 80, 443, 22
ufw allow from 192.168.99.0/24 to any port 22
ufw allow from 192.168.99.0/24 to any port 80
ufw allow from 192.168.99.0/24 to any port 443
```

---

## Despliegue Completo

```bash
# 1. Generar certificados SSL
./scripts/generate-ssl-internal.sh

# 2. Configurar firewall
sudo ./scripts/setup-firewall-internal.sh

# 3. Configurar DNS en clientes (Opción 1, 2 o 3)

# 4. Desplegar aplicación
./scripts/deploy-internal.sh

# 5. Verificar
curl -k https://www.recibopagosclebc.local/health
```