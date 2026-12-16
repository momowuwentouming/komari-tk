#!/bin/sh
set -e
: "${UUID:?UUID env var is required}"
# KOMARI_ENDPOINT=https://tk-rail.go.altare.global
# KOMARI_TOKEN=<cloady-usw1 token from Altare bootstrap>  (preferred)
# or KOMARI_AUTO_DISCOVERY_KEY=<key> (registers a new client each fresh fs)
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY

cat > /usr/local/bin/xray/config.json <<EOF
{"log":{"loglevel":"warning"},
 "inbounds":[{"port":8080,"protocol":"vless",
   "settings":{"clients":[{"id":"${UUID}","flow":""}],"decryption":"none"},
   "streamSettings":{"network":"ws","security":"none","wsSettings":{"path":"/tk-rail"}}}],
 "outbounds":[{"protocol":"freedom","tag":"direct"}]}
EOF

if [ -n "$KOMARI_ENDPOINT" ]; then
  ( while true; do
      if [ -n "$KOMARI_TOKEN" ]; then
        /usr/local/bin/komari-agent -e "$KOMARI_ENDPOINT" -t "$KOMARI_TOKEN" \
          --disable-auto-update --disable-web-ssh || true
      elif [ -n "$KOMARI_AUTO_DISCOVERY_KEY" ]; then
        /usr/local/bin/komari-agent -e "$KOMARI_ENDPOINT" \
          --auto-discovery "$KOMARI_AUTO_DISCOVERY_KEY" \
          --disable-auto-update --disable-web-ssh || true
      else
        echo "no KOMARI_TOKEN/AUTO_DISCOVERY_KEY, agent disabled" >&2; sleep 3600
      fi
      sleep 5
    done ) &
fi

exec /usr/local/bin/xray/xray run -config /usr/local/bin/xray/config.json
