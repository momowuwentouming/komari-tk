FROM alpine:3.21
ARG KOMARI_VERSION=1.6.2
ARG AGENT_VERSION=1.6.20
ARG THEME_VERSION=v1.3.22
RUN apk add --no-cache ca-certificates curl unzip nginx python3 libcap \
 && curl -fsSL -o /tmp/xray.zip https://github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip \
 && mkdir -p /usr/local/bin/xray /opt/komari \
 && unzip -q /tmp/xray.zip -d /usr/local/bin/xray && chmod +x /usr/local/bin/xray/xray \
 && curl -fsSL -o /usr/local/bin/komari https://github.com/komari-monitor/komari/releases/download/${KOMARI_VERSION}/komari-linux-amd64 \
 && curl -fsSL -o /usr/local/bin/komari-agent https://github.com/komari-monitor/komari-agent/releases/download/${AGENT_VERSION}/komari-agent-linux-amd64 \
 && curl -fsSL -o /opt/komari/theme.zip https://github.com/casiuna/Glassmorphism-Enhanced/releases/download/${THEME_VERSION}/Glassmorphism-Enhanced-${THEME_VERSION}.zip \
 && chmod +x /usr/local/bin/komari /usr/local/bin/komari-agent \
 && setcap cap_net_raw+ep /usr/local/bin/komari-agent || true \
 && rm /tmp/xray.zip
COPY nginx.conf /etc/nginx/nginx.conf
COPY bootstrap.py /opt/komari/bootstrap.py
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh && mkdir -p /app/data /run/nginx
WORKDIR /app
EXPOSE 8080
ENTRYPOINT ["/entrypoint.sh"]
