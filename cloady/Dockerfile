FROM alpine:3.21
ARG AGENT_VERSION=1.6.20
RUN apk add --no-cache ca-certificates curl unzip libcap \
 && curl -fsSL -o /tmp/xray.zip https://github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip \
 && mkdir -p /usr/local/bin/xray \
 && unzip -q /tmp/xray.zip -d /usr/local/bin/xray && chmod +x /usr/local/bin/xray/xray \
 && curl -fsSL -o /usr/local/bin/komari-agent https://github.com/komari-monitor/komari-agent/releases/download/${AGENT_VERSION}/komari-agent-linux-amd64 \
 && chmod +x /usr/local/bin/komari-agent \
 && setcap cap_net_raw+ep /usr/local/bin/komari-agent || true \
 && rm /tmp/xray.zip
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 8080
ENTRYPOINT ["/entrypoint.sh"]
