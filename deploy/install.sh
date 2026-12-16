#!/bin/bash
# Ubuntu / Amazon Linux 安装脚本。
# 网站由服务器上已经在跑的 Nginx 提供。本脚本只添加 jphorseracing.xyz，不改其他站点。
# 用法: sudo bash deploy/install.sh
# 应用只监听 127.0.0.1:8765。安全组需要放行 80 和 443。

set -euo pipefail

DOMAIN="jphorseracing.xyz"
APP_DIR="/opt/horse-racing"
APP_USER="horserace"
APP_PORT="8765"
WEBROOT="/var/www/letsencrypt"
CERTBOT="/opt/certbot/bin/certbot"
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
    apt_get_install python3 python3-venv python3-pip rsync curl ca-certificates tar
    ;;
  amzn)
    pkg_install python3 python3-pip rsync curl ca-certificates tar
    ;;
  *)
    echo "当前系统是 ${ID:-unknown}，这个脚本用于 Ubuntu 或 Amazon Linux。"
    exit 1
    ;;
esac
if ! systemctl cat nginx.service >/dev/null 2>&1; then
  echo "没有找到 Nginx 服务。这台服务器的网站由 Nginx 提供。"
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
    if curl -fsS -o /dev/null "http://127.0.0.1:${APP_PORT}/" 2>/dev/null; then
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

ssl_listen_block() {
  local found=0
  local line
  while IFS= read -r line; do
    [[ -z "$line" ]] && continue
    printf '    %s;\n' "$line"
    found=1
  done < <(nginx -T 2>/dev/null | awk '
    /^# configuration file / {
      file = $0
      sub(/^# configuration file /, "", file)
      sub(/:$/, "", file)
      next
    }
    file ~ /horse-racing\.conf$/ { next }
    /^[[:space:]]*listen[[:space:]]/ && /443/ && /ssl/ {
      line = $0
      sub(/^[[:space:]]*/, "", line)
      sub(/;[[:space:]]*$/, "", line)
      gsub(/default_server/, "", line)
      gsub(/[[:space:]]+/, " ", line)
      sub(/ $/, "", line)
      if (!seen[line]++) print line
    }
  ')
  if [[ "$found" -eq 0 ]]; then
    printf '    listen 443 ssl;\n'
    if [[ -f /proc/net/if_inet6 ]]; then
      printf '    listen [::]:443 ssl;\n'
    fi
  fi
}

placeholder_cert() {
  local dir="/etc/nginx/ssl"
  local crt="${dir}/${DOMAIN}.crt"
  local key="${dir}/${DOMAIN}.key"
  mkdir -p "$dir"
  if [[ ! -s "$crt" || ! -s "$key" ]]; then
    openssl req -x509 -nodes -newkey rsa:2048 -days 7 -quiet \
      -keyout "$key" -out "$crt" \
      -subj "/CN=${DOMAIN}" \
      -addext "subjectAltName=DNS:${DOMAIN}"
    chmod 644 "$crt"
    chmod 640 "$key"
  fi
}

write_nginx() {
  local mode="$1"
  previous=""
  if [[ -f /etc/nginx/conf.d/horse-racing.conf ]]; then
    previous="$(mktemp)"
    cp -a /etc/nginx/conf.d/horse-racing.conf "$previous"
  fi
  local le_cert="/etc/letsencrypt/live/${DOMAIN}/fullchain.pem"
  local le_key="/etc/letsencrypt/live/${DOMAIN}/privkey.pem"
  local cert="$le_cert"
  local key="$le_key"
  if [[ ! -s "$le_cert" || ! -s "$le_key" ]]; then
    placeholder_cert
    cert="/etc/nginx/ssl/${DOMAIN}.crt"
    key="/etc/nginx/ssl/${DOMAIN}.key"
    mode="http"
  fi
  local v6=""
  if [[ -f /proc/net/if_inet6 ]]; then
    v6=$'\n    listen [::]:80;'
  fi
  local ssl_listen
  ssl_listen="$(ssl_listen_block)"
  cat > /etc/nginx/conf.d/horse-racing.conf <<EOF
server {
    listen 80;${v6}
    server_name ${DOMAIN};

    location /.well-known/acme-challenge/ {
        default_type text/plain;
        root ${WEBROOT};
    }
EOF
  if [[ "$mode" == "https" ]]; then
    cat >> /etc/nginx/conf.d/horse-racing.conf <<EOF
    location / {
        return 301 https://\$host\$request_uri;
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
  cat >> /etc/nginx/conf.d/horse-racing.conf <<EOF

server {
${ssl_listen}
    server_name ${DOMAIN};

    ssl_certificate ${cert};
    ssl_certificate_key ${key};
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_session_timeout 1d;

    location /.well-known/acme-challenge/ {
        default_type text/plain;
        root ${WEBROOT};
    }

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
}

reload_nginx() {
  if ! nginx -t; then
    if [[ -n "${previous:-}" && -f "$previous" ]]; then
      cp -a "$previous" /etc/nginx/conf.d/horse-racing.conf
      echo "Nginx 配置校验失败，已撤回赛马站点的这次修改。其他站点保持原样。"
    else
      rm -f /etc/nginx/conf.d/horse-racing.conf
      echo "Nginx 配置校验失败，已去掉赛马站点配置。其他站点保持原样。"
    fi
    exit 1
  fi
  systemctl reload nginx
}

echo "==> 配置 Nginx"
echo "只添加 ${DOMAIN}，不改动其他站点。"
mkdir -p "$WEBROOT/.well-known/acme-challenge" /etc/nginx/conf.d
rm -f /etc/caddy/sites/jphorseracing.xyz.caddy
write_nginx http
reload_nginx
printf 'ok' > "$WEBROOT/.well-known/acme-challenge/local-check"
if [[ "$(curl -fsS -H "Host: ${DOMAIN}" http://127.0.0.1/.well-known/acme-challenge/local-check || true)" != "ok" ]]; then
  echo "本机 80 端口没有按域名 ${DOMAIN} 返回校验文件。其他站点未改动。"
  exit 1
fi
if [[ "$(curl -kfsS --resolve "${DOMAIN}:443:127.0.0.1" "https://${DOMAIN}/.well-known/acme-challenge/local-check" || true)" != "ok" ]]; then
  echo "本机 443 端口没有按域名 ${DOMAIN} 返回校验文件。其他站点未改动。"
  echo "当前证书:"
  echo | openssl s_client -connect 127.0.0.1:443 -servername "$DOMAIN" 2>/dev/null | openssl x509 -noout -subject -ext subjectAltName 2>/dev/null || true
  exit 1
fi

echo "==> 申请 Let's Encrypt 证书"
if [[ ! -x "$CERTBOT" ]]; then
  python3 -m venv /opt/certbot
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
  reload_nginx
  subject="$(echo | openssl s_client -connect 127.0.0.1:443 -servername "$DOMAIN" 2>/dev/null | openssl x509 -noout -subject 2>/dev/null || true)"
  if [[ "$subject" == *"$DOMAIN"* ]]; then
    echo
    echo "部署完成: https://${DOMAIN}/"
    echo "后台:     https://${DOMAIN}/admin"
  else
    echo "证书已保存，但 443 仍没有返回 ${DOMAIN} 的证书: ${subject}"
    exit 1
  fi
else
  echo
  echo "证书没签下来。Nginx 和其他站点没有被停掉。"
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
