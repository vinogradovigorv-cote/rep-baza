#!/bin/sh
set -e
cd /app/bot && python main.py &
cd /app/api && exec uvicorn main:app --host 0.0.0.0 --port 8000
