#!/bin/bash
# Birinchi marta SSL sertifikat olish uchun.
# Serverda bir marta ishga tushiring: bash init-letsencrypt.sh
#
# Topologiya: nginx va certbot fayllari florella repositoriysida emas,
# reverse-proxy stackida (samsebweb) turadi. Florella esa unga
# `samsebweb_app-network` tashqi tarmog'i orqali ulanadi.
# Shu sabab skript ikkala stack bilan ham ishlaydi.

set -euo pipefail

DOMAIN="${DOMAIN:-florella-cafe.uz}"
EMAIL="${EMAIL:-abdufattohfattoyev0@gmail.com}"

# Florella repo (shu skript turgan papka)
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Reverse-proxy stack: nginx + certbot papkalari shu yerda
PROXY_DIR="${PROXY_DIR:-$(dirname "$APP_DIR")/samsebweb}"
CERTBOT_PATH="$PROXY_DIR/certbot"

if [ ! -d "$PROXY_DIR" ]; then
    echo "XATO: proxy stack topilmadi: $PROXY_DIR"
    echo "To'g'ri yo'lni ko'rsating:  PROXY_DIR=/path/to/samsebweb bash init-letsencrypt.sh"
    exit 1
fi

echo ">>> Certbot papkalarini yaratish ($CERTBOT_PATH)..."
mkdir -p "$CERTBOT_PATH/conf" "$CERTBOT_PATH/www"

echo ">>> Let's Encrypt tavsiya etilgan sozlamalarni yuklab olish..."
curl -fsS https://raw.githubusercontent.com/certbot/certbot/master/certbot-nginx/certbot_nginx/_internal/tls_configs/options-ssl-nginx.conf \
    -o "$CERTBOT_PATH/conf/options-ssl-nginx.conf"

curl -fsS https://raw.githubusercontent.com/certbot/certbot/master/certbot/certbot/ssl-dhparams.pem \
    -o "$CERTBOT_PATH/conf/ssl-dhparams.pem"

echo ">>> Vaqtinchalik sertifikat yaratish (nginx ishga tushishi uchun)..."
mkdir -p "$CERTBOT_PATH/conf/live/$DOMAIN"
openssl req -x509 -nodes -newkey rsa:4096 -days 1 \
    -keyout "$CERTBOT_PATH/conf/live/$DOMAIN/privkey.pem" \
    -out    "$CERTBOT_PATH/conf/live/$DOMAIN/fullchain.pem" \
    -subj "/CN=localhost" 2>/dev/null

echo ">>> Florella ishga tushirish..."
docker compose -f "$APP_DIR/docker-compose.yml" up -d

echo ">>> Proxy stack (nginx) ishga tushirish..."
docker compose -f "$PROXY_DIR/docker-compose.yml" up -d

echo ">>> Vaqtinchalik sertifikatni o'chirish..."
rm -rf "$CERTBOT_PATH/conf/live/$DOMAIN"

echo ">>> Haqiqiy sertifikat olish..."
docker run --rm \
    -v "$CERTBOT_PATH/conf:/etc/letsencrypt" \
    -v "$CERTBOT_PATH/www:/var/www/certbot" \
    certbot/certbot certonly \
    --webroot \
    --webroot-path /var/www/certbot \
    --email "$EMAIL" \
    --agree-tos \
    --no-eff-email \
    -d "$DOMAIN" \
    -d "www.$DOMAIN"

echo ">>> Nginx qayta yuklash..."
NGINX_CONTAINER="${NGINX_CONTAINER:-$(docker ps --filter "name=nginx" --format '{{.Names}}' | head -n 1)}"
if [ -n "$NGINX_CONTAINER" ]; then
    docker exec "$NGINX_CONTAINER" nginx -s reload
else
    echo "OGOHLANTIRISH: nginx konteyneri topilmadi, qo'lda reload qiling."
fi

echo
echo ">>> Hammasi tayyor! https://$DOMAIN ochiq."
echo
echo "Sertifikat 90 kun amal qiladi. Avtomatik yangilash uchun cron qo'shing:"
echo "  0 3 * * * docker run --rm -v $CERTBOT_PATH/conf:/etc/letsencrypt -v $CERTBOT_PATH/www:/var/www/certbot certbot/certbot renew --quiet && docker exec ${NGINX_CONTAINER:-nginx} nginx -s reload"
