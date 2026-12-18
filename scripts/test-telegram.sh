#!/bin/sh
set -eu
: "${TELEGRAM_BOT_TOKEN:?Set TELEGRAM_BOT_TOKEN}"
: "${TELEGRAM_CHAT_ID:?Set TELEGRAM_CHAT_ID}"
curl --fail --silent --show-error --output /dev/null --max-time 20 \
  --data-urlencode "chat_id=${TELEGRAM_CHAT_ID}" \
  --data-urlencode "text=${1:-Smart Home notification test}" \
  "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage"
