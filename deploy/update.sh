#!/bin/bash
# 在服务器上拉取最新代码并重启。线上数据库会先备份，再原样放回去。
# 用法: bash deploy/update.sh

set -euo pipefail

APP_DIR="/home/ubuntu/Horse-racing"
APP_USER="ubuntu"
SERVICE="horse-racing"
PORT="8765"

if [[ ! -d "$APP_DIR/.git" ]]; then
  echo "找不到代码仓库: $APP_DIR"
  exit 1
fi

cd "$APP_DIR"

if [[ ! -f data/racing.sqlite ]]; then
  echo "没有线上数据库 data/racing.sqlite，已停止。"
  exit 1
fi

echo "==> 停服务"
sudo systemctl stop "$SERVICE"

stamp="$(date +%Y%m%d%H%M%S)"
backup="data/racing.sqlite.${stamp}.bak"
if command -v sqlite3 >/dev/null 2>&1; then
  sqlite3 data/racing.sqlite "PRAGMA wal_checkpoint(TRUNCATE);"
fi
cp -a data/racing.sqlite "$backup"
echo "数据库已备份到 $backup"

keep="$(mktemp)"
cp -a data/racing.sqlite "$keep"

echo "==> 拉取代码"
git checkout -- data/racing.sqlite
git pull --ff-only origin main
cp -a "$keep" data/racing.sqlite
rm -f "$keep" data/racing.sqlite-wal data/racing.sqlite-shm

if [[ -x venv/bin/pip ]]; then
  echo "==> 安装依赖"
  venv/bin/pip install -r requirements.txt
fi

sudo chown -R "$APP_USER:$APP_USER" data
sudo chmod u+rw data/racing.sqlite

echo "==> 启动服务"
sudo systemctl start "$SERVICE"
ready=0
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  if curl -fsS -o /dev/null "http://127.0.0.1:${PORT}/"; then
    ready=1
    break
  fi
  sleep 1
done
if [[ "$ready" -ne 1 ]]; then
  echo "程序没有在 127.0.0.1:${PORT} 起来。最近日志:"
  sudo journalctl -u "$SERVICE" -n 50 --no-pager || true
  exit 1
fi

echo "已更新。线上数据库仍是更新前那一份，备份在 $backup"
