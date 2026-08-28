#!/usr/bin/env bash
set -e

cd /root/autodl-tmp/LLaMA-Factory
export API_HOST=127.0.0.1
export API_PORT=8000
export API_MODEL_NAME=Qwen3-VL-8B-Freeze-Xuejie
exec /root/miniconda3/bin/llamafactory-cli api /root/autodl-tmp/chat-web/inference.yaml
