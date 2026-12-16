#!/usr/bin/env python3
"""Idempotent Komari bootstrap: install, clients, 3-network ping tasks, theme.
Env: KOMARI_ADMIN_USER, KOMARI_ADMIN_PASSWORD (required first run),
     KOMARI_AUTO_DISCOVERY_KEY (optional, >=12 chars), KOMARI_PRIVATE_SITE=1
Writes client tokens to /app/data/bootstrap.json (0600). Never prints secrets."""
import json, os, pathlib, time, urllib.request, urllib.error, http.cookiejar, uuid as uuidlib

BASE = "http://127.0.0.1:25774"
DATA = pathlib.Path("/app/data")
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def req(method, path, data=None, headers=None, raw=None):
    h = {"Content-Type": "application/json"}; h.update(headers or {})
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    r = urllib.request.Request(BASE + path, data=body, headers=h, method=method)
    with op.open(r, timeout=30) as resp:
        b = resp.read()
        return json.loads(b) if b else {}

for _ in range(60):
    try:
        st = req("GET", "/api/install/status"); break
    except Exception:
        try:
            req("GET", "/api/public"); st = {"data": {"required": False}}; break
        except Exception:
            time.sleep(1)
else:
    raise SystemExit("komari server not reachable")

user = os.environ.get("KOMARI_ADMIN_USER", "admin")
password = os.environ["KOMARI_ADMIN_PASSWORD"]
if (st.get("data") or {}).get("required"):
    req("POST", "/api/install/complete", {
        "username": user, "password": password,
        "sitename": os.environ.get("KOMARI_SITENAME", "tk-rail monitor"),
        "description": "", "metric_dsn": "./data/metrics.db"})
    print("install completed", flush=True)
    time.sleep(2)

req("POST", "/api/login", {"username": user, "password": password})

settings = {}
if os.environ.get("KOMARI_AUTO_DISCOVERY_KEY"):
    settings["auto_discovery_key"] = os.environ["KOMARI_AUTO_DISCOVERY_KEY"]
if os.environ.get("KOMARI_PRIVATE_SITE") == "1":
    settings["private_site"] = True
if settings:
    req("POST", "/api/admin/settings/", settings)

existing = {c["name"]: c for c in req("GET", "/api/admin/client/list")}
clients = {}
for name in ["altare-la", "cloady-usw1"]:
    if name in existing:
        clients[name] = {"uuid": existing[name]["uuid"], "token": existing[name]["token"]}
    else:
        d = req("POST", "/api/admin/client/add", {"name": name})  # flat {uuid,token}
        clients[name] = {"uuid": d["uuid"], "token": d["token"]}
        print("client created:", name, flush=True)
uuids = [c["uuid"] for c in clients.values()]

tasks = req("GET", "/api/admin/ping/").get("data", [])
have = {t["target"] for t in tasks}
for name, target in [("电信", "202.96.209.133"), ("联通", "210.22.97.1"), ("移动", "211.136.112.200")]:
    if target not in have:
        req("POST", "/api/admin/ping/add", {"name": name, "target": target, "type": "icmp",
                                            "interval": 60, "clients": uuids, "default_on": True})
        print("ping task created:", name, target, flush=True)

themes = req("GET", "/api/admin/theme/list").get("data", [])
if not any(t.get("short") == "Enhanced" for t in themes):
    p = pathlib.Path("/opt/komari/theme.zip"); data = p.read_bytes()
    init = req("POST", "/api/admin/upload/init",
               {"purpose": "theme", "size": len(data), "filename": p.name})["data"]
    uid, cs = init["upload_id"], init["chunk_size"]  # 5 MiB chunks
    for i in range((len(data) + cs - 1) // cs):
        boundary = "----" + uuidlib.uuid4().hex
        body = b""
        for k, v in [("upload_id", uid), ("chunk_index", str(i))]:
            body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="chunk_data"; '
                 f'filename="chunk"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
        body += data[i*cs:(i+1)*cs] + f"\r\n--{boundary}--\r\n".encode()
        req("POST", "/api/admin/upload/chunk", raw=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    req("POST", "/api/admin/upload/merge", {"upload_id": uid})
    print("theme uploaded", flush=True)
req("GET", "/api/admin/theme/set?theme=Enhanced")

out = DATA / "bootstrap.json"
out.write_text(json.dumps(clients)); os.chmod(out, 0o600)
print("bootstrap done; tokens in", out, flush=True)
