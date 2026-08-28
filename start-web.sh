#!/usr/bin/env bash
set -e

cd /root/autodl-tmp/chat-web
exec /root/miniconda3/bin/python -m uvicorn app:app --host 0.0.0.0 --port 6006
