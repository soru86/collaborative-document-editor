#!/bin/sh
set -eu

: "${PORT:=80}"
: "${API_ORIGIN:=http://api:8000}"

envsubst '${PORT} ${API_ORIGIN}' \
  < /etc/nginx/templates/default.conf.template \
  > /etc/nginx/http.d/default.conf

exec nginx -g "daemon off;"
