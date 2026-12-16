#!/bin/bash
# Ubuntu / Amazon Linux 安装脚本。
# 网站由服务器上已经在跑的 Caddy 提供。本脚本只添加 jphorseracing.xyz，不改其他站点。
# 用法: sudo bash deploy/install.sh
# 应用只监听 127.0.0.1:8765。安全组需要放行 80 和 443。

set -euo pipefail

DOMAIN="jphorseracing.xyz"
APP_DIR="/opt/horse-racing"
APP_USER="horserace"
APP_PORT="8765"
SRC="$(cd "$(dirname "$0")/.." && pwd)"

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  exec sudo bash "$0" "$@"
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
if ! command -v caddy >/dev/null 2>&1; then
  echo "没有找到 Caddy。这台服务器的网站由 Caddy 提供，请先装好再运行本脚本。"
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

configure_caddy() {
  local caddyfile="/etc/caddy/Caddyfile"
  local site_dir="/etc/caddy/sites"
  local site_file="${site_dir}/jphorseracing.xyz.caddy"
  local import_line="import /etc/caddy/sites/*.caddy"
  local backup="${caddyfile}.horse-racing-bak"
  mkdir -p "$site_dir"
  if [[ -f "$caddyfile" ]] && grep -Eq "^[[:space:]]*${DOMAIN}[[:space:]]*\{" "$caddyfile"; then
    echo "主 Caddyfile 里已经有 ${DOMAIN}，不另加站点文件。"
    rm -f "$site_file"
    return 0
  fi
  cat > "$site_file" <<EOF
${DOMAIN} {
	reverse_proxy 127.0.0.1:${APP_PORT}
}
EOF
  if [[ ! -f "$caddyfile" ]]; then
    printf '%s\n' "$import_line" > "$caddyfile"
  elif ! grep -Fq "$import_line" "$caddyfile"; then
    cp -a "$caddyfile" "$backup"
    printf '\n%s\n' "$import_line" >> "$caddyfile"
  fi
  if ! caddy validate --config "$caddyfile" --adapter caddyfile; then
    echo "Caddy 配置校验失败，已撤回这次修改。其他站点保持原样。"
    if [[ -f "$backup" ]]; then
      mv "$backup" "$caddyfile"
    fi
    rm -f "$site_file"
    return 1
  fi
  rm -f "$backup"
}

echo "==> 交给 Caddy"
echo "只添加 ${DOMAIN}，不改动其他站点。"
if ! systemctl cat caddy.service >/dev/null 2>&1; then
  echo "找不到 systemd 里的 caddy 服务。请确认 Caddy 是用安装包装的。"
  exit 1
fi
added=0
if configure_caddy; then
  added=1
fi
if systemctl cat nginx.service >/dev/null 2>&1; then
  echo "停掉之前误装的 Nginx，把 80 和 443 交回 Caddy。"
  systemctl disable --now nginx >/dev/null 2>&1 || true
fi
rm -f /etc/nginx/conf.d/horse-racing.conf
systemctl unmask caddy >/dev/null 2>&1 || true
systemctl enable caddy
systemctl reload-or-restart caddy
if [[ "$added" -ne 1 ]]; then
  echo "赛马站点没有写入 Caddy。Caddy 已重新启动，其他站点应已恢复。"
  exit 1
fi

echo "==> 等待证书"
ready=0
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  if curl -fsS -o /dev/null --max-time 5 "https://${DOMAIN}/"; then
    ready=1
    break
  fi
  sleep 2
done
if [[ "$ready" -eq 1 ]]; then
  echo
  echo "部署完成: https://${DOMAIN}/"
  echo "后台:     https://${DOMAIN}/admin"
else
  echo
  echo "Caddy 已加载 ${DOMAIN}，但 HTTPS 还没通。最近日志:"
  journalctl -u caddy -n 40 --no-pager || true
  ss -tlnp | grep -E ':80|:443' || true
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
