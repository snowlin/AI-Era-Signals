#!/usr/bin/env bash

set -euo pipefail

CONTAINER_NAME="${OLLAMA_CONTAINER_NAME:-ollama}"
IMAGE_NAME="${OLLAMA_IMAGE:-ollama/ollama:latest}"
VOLUME_NAME="${OLLAMA_VOLUME:-ollama}"
PORT="${OLLAMA_PORT:-11434}"
MODEL="${1:-}"

log() {
  printf "\033[1;34m[Ollama]\033[0m %s\n" "$1"
}

success() {
  printf "\033[1;32m[完成]\033[0m %s\n" "$1"
}

error() {
  printf "\033[1;31m[错误]\033[0m %s\n" "$1" >&2
}

# 1. 检查 Docker 命令
if ! command -v docker >/dev/null 2>&1; then
  error "未检测到 Docker，请先安装 Docker Desktop 或 Docker Engine。"
  exit 1
fi

# 2. 检查 Docker 服务
if ! docker info >/dev/null 2>&1; then
  error "Docker 尚未启动，请先启动 Docker Desktop 或 Docker 服务。"
  exit 1
fi

# 3. 判断容器是否存在
if docker container inspect "$CONTAINER_NAME" >/dev/null 2>&1; then
  RUNNING_STATUS="$(docker inspect -f '{{.State.Running}}' "$CONTAINER_NAME")"

  if [ "$RUNNING_STATUS" = "true" ]; then
    log "容器 $CONTAINER_NAME 已经在运行。"
  else
    log "正在启动已有容器 $CONTAINER_NAME ..."
    docker start "$CONTAINER_NAME" >/dev/null
  fi
else
  log "未发现 Ollama 容器，正在创建..."

  docker run -d \
    --name "$CONTAINER_NAME" \
    --restart unless-stopped \
    -p "${PORT}:11434" \
    -v "${VOLUME_NAME}:/root/.ollama" \
    "$IMAGE_NAME" >/dev/null
fi

# 4. 等待 API 可用
log "正在等待 Ollama API 启动..."

MAX_RETRIES=30
RETRY_INTERVAL=2

for ((i = 1; i <= MAX_RETRIES; i++)); do
  if curl -fsS "http://localhost:${PORT}/api/tags" >/dev/null 2>&1; then
    success "Ollama 已启动：http://localhost:${PORT}"
    break
  fi

  if [ "$i" -eq "$MAX_RETRIES" ]; then
    error "Ollama API 启动超时。"
    echo
    docker logs --tail 50 "$CONTAINER_NAME"
    exit 1
  fi

  sleep "$RETRY_INTERVAL"
done

# 5. 可选：自动拉取指定模型
if [ -n "$MODEL" ]; then
  log "正在检查模型：$MODEL"

  if docker exec "$CONTAINER_NAME" ollama list \
    | awk 'NR > 1 {print $1}' \
    | grep -Fxq "$MODEL"; then
    success "模型 $MODEL 已存在。"
  else
    log "正在拉取模型 $MODEL，这可能需要一些时间..."
    docker exec -it "$CONTAINER_NAME" ollama pull "$MODEL"
    success "模型 $MODEL 拉取完成。"
  fi
fi

echo
docker ps \
  --filter "name=^/${CONTAINER_NAME}$" \
  --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"