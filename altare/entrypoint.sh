#!/bin/sh
set -e
: "${UUID:?UUID env var is required}"
: "${KOMARI_ADMIN_PASSWORD:?KOMARI_ADMIN_PASSWORD env var is required}"
PORT="${SERVER_PORT:-8080}"
mkdir -p /app/data /run/nginx
sed -i "s/__PORT__/${PORT}/" /etc/nginx/nginx.conf
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY

cat > /usr/local/bin/xray/config.json <<EOF
{"log":{"loglevel":"warning"},
 "inbounds":[{"port":8081,"protocol":"vless",
   "settings":{"clients":[{"id":"${UUID}","flow":""}],"decryption":"none"},
   "streamSettings":{"network":"ws","security":"none","wsSettings":{"path":"/tk-rail"}}}],
 "outbounds":[{"protocol":"freedom","tag":"direct"}]}
EOF

cd /app
/usr/local/bin/xray/xray run -config /usr/local/bin/xray/config.json &
XRAY_PID=$!
# cwd /app => ./data == /app/data (theme/, metrics.db, uploads); db pinned too
/usr/local/bin/komari server -l 127.0.0.1:25774 -d /app/data/komari.db &
KOMARI_PID=$!

python3 /opt/komari/bootstrap.py

TOKEN=$(python3 -c "import json;print(json.load(open('/app/data/bootstrap.json'))['altare-la']['token'])")
( while true; do
    /usr/local/bin/komari-agent -e http://127.0.0.1:25774 -t "$TOKEN" \
      --disable-auto-update --disable-web-ssh || true
    sleep 5
  done ) &
AGENT_PID=$!

nginx -t
nginx -g 'daemon off;' &
NGINX_PID=$!

trap 'kill $XRAY_PID $KOMARI_PID $AGENT_PID $NGINX_PID 2>/dev/null; exit 0' TERM INT
# exit (restart container) if any core process dies
while kill -0 $XRAY_PID 2>/dev/null && kill -0 $KOMARI_PID 2>/dev/null && kill -0 $NGINX_PID 2>/dev/null; do
  sleep 5
done
echo "core process died, exiting" >&2
kill $XRAY_PID $KOMARI_PID $AGENT_PID $NGINX_PID 2>/dev/null || true
exit 1
