#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
git pull origin main
cp -n .env.example .env || true
echo "Проверь .env (BOT_TOKEN, ADMIN_TG_ID, WEBAPP_URL)"
docker compose up -d --build
docker compose logs -f --tail=50 api bot
