#!/bin/bash
# Ubuntu / Amazon Linux 安装脚本
# 用法（在解压后的项目目录里）:
#   sudo bash deploy/install.sh
#
# 可选: CERTBOT_EMAIL=you@example.com sudo -E bash deploy/install.sh
# 安全组或防火墙需要放行 80 和 443。应用只监听 127.0.0.1:8765。

set -euo pipefail

DOMAIN="jphorseracing.xyz"
APP_DIR="/opt/horse-racing"
APP_USER="horserace"
APP_PORT="8765"
CERTBOT="/opt/certbot/bin/certbot"
WEBROOT="/var/www/letsencrypt"
SRC="$(cd "$(dirname "$0")/.." && pwd)"

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  exec sudo --preserve-env=CERTBOT_EMAIL bash "$0" "$@"
fi

if [[ ! -f /etc/os-release ]]; then
  echo "找不到 /etc/os-release，这个脚本用于 Ubuntu 或 Amazon Linux。"
  exit 1
fi
# shellcheck disable=SC1091
. /etc/os-release

pkg_install() {
  if command -v dnf >/dev/null 2>&1; then
    dnf install -y "$@"
  else
    yum install -y "$@"
  fi
}

apt_get_install() {
  export DEBIAN_FRONTEND=noninteractive
  local attempt
  for attempt in 1 2; do
    if [[ "$attempt" -eq 2 ]]; then
      echo "软件源索引和安装包对不上，正在清掉缓存后重试"
      apt-get clean
      rm -rf /var/lib/apt/lists/*
    fi
    apt-get update
    if apt-get install -y --no-install-recommends "$@"; then
      return 0
    fi
  done
  return 1
}

echo "==> 安装系统包（${ID:-unknown} ${VERSION_ID:-}）"
case "${ID:-}" in
  ubuntu|debian)
    apt_get_install python3 python3-venv python3-pip nginx rsync curl ca-certificates tar
    ;;
  amzn)
    pkg_install python3 python3-pip rsync curl ca-certificates tar
    if ! pkg_install nginx; then
      if [[ "${VERSION_ID:-}" == "2" ]] && command -v amazon-linux-extras >/dev/null 2>&1; then
        amazon-linux-extras install -y nginx1
      fi
    fi
    ;;
  *)
    echo "当前系统是 ${ID:-unknown}，这个脚本用于 Ubuntu 或 Amazon Linux。"
    exit 1
    ;;
esac
if ! command -v nginx >/dev/null 2>&1; then
  echo "nginx 没有安装成功。"
  exit 1
fi

if ! id "$APP_USER" >/dev/null 2>&1; then
  nologin=/usr/sbin/nologin
  if [[ ! -x "$nologin" ]]; then
    nologin=/sbin/nologin
  fi
  useradd --system --no-create-home --home-dir "$APP_DIR" --shell "$nologin" "$APP_USER"
fi

echo "==> 安装程序到 ${APP_DIR}"
mkdir -p "$APP_DIR/data"
if [[ "$SRC" != "$APP_DIR" ]]; then
  rsync -a --delete \
    --exclude '.git/' \
    --exclude '.cursor/' \
    --exclude 'venv/' \
    --exclude '__pycache__/' \
    --exclude '*.pyc' \
    --exclude '.env' \
    --exclude 'dist/' \
    --exclude 'data/*.sqlite' \
    --exclude 'data/*.sqlite-wal' \
    --exclude 'data/*.sqlite-shm' \
    "$SRC/" "$APP_DIR/"
fi
mkdir -p "$APP_DIR/data"
if [[ ! -f "$APP_DIR/data/racing.sqlite" ]]; then
  if [[ ! -f "$SRC/data/racing.sqlite" ]]; then
    echo "安装包里没有 data/racing.sqlite。"
    exit 1
  fi
  cp -a "$SRC/data/racing.sqlite" "$APP_DIR/data/racing.sqlite"
fi
if [[ -f "$APP_DIR/.env" ]]; then
  chmod 600 "$APP_DIR/.env"
fi

make_venv() {
  local dest="$1"
  if [[ -x "$dest/bin/python" ]]; then
    return 0
  fi
  rm -rf "$dest"
  if python3 -m venv "$dest"; then
    return 0
  fi
  pkg_install python3-virtualenv || true
  rm -rf "$dest"
  if python3 -m virtualenv "$dest"; then
    return 0
  fi
  python3 -m pip install virtualenv
  rm -rf "$dest"
  python3 -m virtualenv "$dest"
}

echo "==> 创建 Python 虚拟环境"
make_venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --upgrade pip
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt"
if ! "$APP_DIR/venv/bin/pip" install "numpy" "opencv-python-headless"; then
  echo "警告: 二维码识别依赖没装上。网站可以打开，扫 USDT 二维码会不可用。"
fi

chown -R "$APP_USER:$APP_USER" "$APP_DIR"

if command -v getenforce >/dev/null 2>&1 && [[ "$(getenforce)" == "Enforcing" ]]; then
  setsebool -P httpd_can_network_connect 1 || true
fi
if systemctl is-active --quiet firewalld; then
  firewall-cmd --permanent --add-service=http
  firewall-cmd --permanent --add-service=https
  firewall-cmd --reload
fi
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q "Status: active"; then
  ufw allow 80/tcp
  ufw allow 443/tcp
fi

echo "==> 注册 systemd 服务"
cat > /etc/systemd/system/horse-racing.service <<EOF
[Unit]
Description=Horse Racing (${DOMAIN})
After=network-online.target
Wants=network-online.target
ConditionPathExists=${APP_DIR}/data/racing.sqlite

[Service]
Type=simple
User=${APP_USER}
Group=${APP_USER}
WorkingDirectory=${APP_DIR}
Environment=PYTHONUNBUFFERED=1
EnvironmentFile=-${APP_DIR}/.env
ExecStart=${APP_DIR}/venv/bin/python server.py
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable horse-racing
if [[ -f "$APP_DIR/data/racing.sqlite" ]]; then
  systemctl restart horse-racing
  ready=0
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    if curl -fsS -o /dev/null "http://127.0.0.1:${APP_PORT}/"; then
      ready=1
      break
    fi
    sleep 1
  done
  if [[ "$ready" -ne 1 ]]; then
    echo "程序没有在 127.0.0.1:${APP_PORT} 起来。最近日志:"
    journalctl -u horse-racing -n 50 --no-pager || true
    exit 1
  fi
else
  systemctl stop horse-racing >/dev/null 2>&1 || true
  echo "还没有 ${APP_DIR}/data/racing.sqlite，服务先不启动。"
fi

isolate_nginx() {
  mkdir -p /etc/nginx/sites-disabled /etc/nginx/conf.d-disabled
  shopt -s nullglob
  local f
  for f in /etc/nginx/sites-enabled/*; do
    mv "$f" /etc/nginx/sites-disabled/
  done
  for f in /etc/nginx/conf.d/*; do
    [[ "$(basename "$f")" == "horse-racing.conf" ]] && continue
    mv "$f" /etc/nginx/conf.d-disabled/
  done
}

write_nginx() {
  local mode="$1"
  local cert="/etc/letsencrypt/live/${DOMAIN}/fullchain.pem"
  local key="/etc/letsencrypt/live/${DOMAIN}/privkey.pem"
  local v6=""
  if [[ -f /proc/net/if_inet6 ]]; then
    v6=$'\n    listen [::]:80 default_server;'
  fi
  cat > /etc/nginx/conf.d/horse-racing.conf <<EOF
server {
    listen 80 default_server;${v6}
    server_name ${DOMAIN};

    location /.well-known/acme-challenge/ {
        default_type text/plain;
        root ${WEBROOT};
    }
EOF
  if [[ "$mode" == "https" ]]; then
    local v6s=""
    if [[ -f /proc/net/if_inet6 ]]; then
      v6s=$'\n    listen [::]:443 ssl default_server;'
    fi
    cat >> /etc/nginx/conf.d/horse-racing.conf <<EOF
    location / {
        return 301 https://\$host\$request_uri;
    }
}

server {
    listen 443 ssl default_server;${v6s}
    server_name ${DOMAIN};

    ssl_certificate ${cert};
    ssl_certificate_key ${key};
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_session_timeout 1d;

    client_max_body_size 12m;
    gzip on;
    gzip_proxied any;
    gzip_types text/css application/javascript application/json image/svg+xml text/plain;
    gzip_min_length 256;

    location / {
        proxy_pass http://127.0.0.1:${APP_PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 120s;
    }
}
EOF
  else
    cat >> /etc/nginx/conf.d/horse-racing.conf <<EOF
    client_max_body_size 12m;

    location / {
        proxy_pass http://127.0.0.1:${APP_PORT};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 120s;
    }
}
EOF
  fi
}

https_ready() {
  echo | openssl s_client -connect 127.0.0.1:443 -servername "$DOMAIN" -verify_return_error -brief >/dev/null 2>&1
}

release_caddy() {
  systemctl disable --now caddy >/dev/null 2>&1 || true
  systemctl disable --now snap.caddy.caddy >/dev/null 2>&1 || true
  if command -v snap >/dev/null 2>&1; then
    snap stop caddy >/dev/null 2>&1 || true
  fi
  if pgrep -x caddy >/dev/null 2>&1 || ss -tlnp 2>/dev/null | grep -E ':443\s' | grep -q caddy; then
    echo "结束仍在运行的 Caddy。它占用 443，没有证书时握手会失败。"
    pkill -x caddy >/dev/null 2>&1 || true
    sleep 1
  fi
  if pgrep -x caddy >/dev/null 2>&1; then
    pkill -9 -x caddy >/dev/null 2>&1 || true
    sleep 1
  fi
}

echo "==> 配置 Nginx"
release_caddy
mkdir -p "$WEBROOT/.well-known/acme-challenge" /etc/nginx/conf.d
isolate_nginx
write_nginx http
nginx -t
systemctl enable nginx
systemctl restart nginx
if ss -tln | grep -q ':443 '; then
  echo "443 仍在监听。申请证书时必须关掉它，否则 Let's Encrypt 会走失败的 HTTPS。"
  ss -tlnp | grep ':443' || true
  exit 1
fi
printf 'ok' > "$WEBROOT/.well-known/acme-challenge/local-check"
if [[ "$(curl -fsS -H "Host: ${DOMAIN}" http://127.0.0.1/.well-known/acme-challenge/local-check || true)" != "ok" ]]; then
  echo "本机 80 端口没有按域名返回校验文件。"
  exit 1
fi

echo "==> 申请 Let's Encrypt 证书"
release_caddy
if [[ ! -x "$CERTBOT" ]]; then
  make_venv /opt/certbot
  /opt/certbot/bin/pip install --upgrade pip
  /opt/certbot/bin/pip install certbot
fi

email_args=(--register-unsafely-without-email)
if [[ -n "${CERTBOT_EMAIL:-}" ]]; then
  email_args=(-m "$CERTBOT_EMAIL")
fi

if "$CERTBOT" certonly --webroot -w "$WEBROOT" \
  --preferred-challenges http \
  --non-interactive --agree-tos --keep-until-expiring \
  "${email_args[@]}" \
  -d "$DOMAIN"; then
  write_nginx https
  nginx -t
  systemctl reload nginx
  if ! https_ready; then
    echo "证书文件已有，但本机 HTTPS 握手失败:"
    echo | openssl s_client -connect 127.0.0.1:443 -servername "$DOMAIN" -brief || true
    exit 1
  fi
  cat > /etc/cron.d/horse-racing-cert <<EOF
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin
0 3,15 * * * root ${CERTBOT} renew --quiet --deploy-hook "systemctl reload nginx"
EOF
  chmod 644 /etc/cron.d/horse-racing-cert
  echo
  echo "部署完成: https://${DOMAIN}/"
  echo "后台:     https://${DOMAIN}/admin"
else
  echo
  echo "证书没签下来。80 端口的校验文件没有被 Let's Encrypt 取到。"
  echo "当前监听:"
  ss -tlnp | grep -E ':80|:443' || true
  echo "修好后重新运行: sudo bash ${APP_DIR}/deploy/install.sh"
fi

if [[ ! -f "$APP_DIR/.env" ]]; then
  echo
  echo "数据库已装到 ${APP_DIR}/data/racing.sqlite"
  echo "请自己创建 ${APP_DIR}/.env ，写法见 ${APP_DIR}/deploy/env.example"
  echo "写好后执行:"
  echo "  sudo chown ${APP_USER}:${APP_USER} ${APP_DIR}/.env"
  echo "  sudo chmod 600 ${APP_DIR}/.env"
  echo "  sudo systemctl restart horse-racing"
else
  echo "配置文件: ${APP_DIR}/.env"
  echo "改完配置后执行: sudo systemctl restart horse-racing"
fi
echo "查看日志:       sudo journalctl -u horse-racing -f"
