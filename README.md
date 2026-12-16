# Komari tk-rail prototype (local only, not deployed)

Versions tested locally 2026-12-16: komari server 1.6.2, agent 1.6.20,
theme casiuna/Glassmorphism-Enhanced v1.3.22 (short name `Enhanced`).

## Layout
- `altare/` — nginx on $SERVER_PORT(8080): `=/tk-rail` -> xray 8081 (existing
  VLESS link unchanged), `/` -> komari 25774. Self agent -> 127.0.0.1:25774.
  Env: UUID, KOMARI_ADMIN_USER, KOMARI_ADMIN_PASSWORD (upper+lower+digit, >=8),
  optional KOMARI_AUTO_DISCOVERY_KEY, KOMARI_PRIVATE_SITE=1, KOMARI_SITENAME.
  Persistence: WORKDIR /app, data in /app/data (komari.db, metrics.db, theme/).
  NOTE: verify Altare persists /app/data across restarts/redeploys; if only a
  specific volume dir persists, move data there.
- `cloady/` — xray 8080 (unchanged entry) + agent.
  Env: UUID, KOMARI_ENDPOINT=https://tk-rail.go.altare.global,
  KOMARI_TOKEN (preferred) or KOMARI_AUTO_DISCOVERY_KEY.
- `altare/bootstrap.py` — idempotent: install -> login -> settings ->
  clients altare-la/cloady-usw1 -> 3 ping tasks -> theme upload+set.
  Tokens -> /app/data/bootstrap.json (0600), never printed.
  Parent flow: deploy Altare first, login to panel API, GET
  /api/admin/client/list to read cloady-usw1 token, set it as Cloady env,
  redeploy Cloady. (Auto-discovery alternative registers a fresh client on
  every fresh filesystem; agent caches auto-discovery.json next to binary.)

## API (verified live locally)
- No ADMIN_USERNAME/PASSWORD env in 1.6.2: first run is install mode,
  GET / -> 307 /install. POST /api/install/complete
  {username,password,sitename,description,metric_dsn:"./data/metrics.db"}
- POST /api/login {username,password} -> session cookie
- POST /api/admin/client/add {name} -> flat {uuid,token} (not wrapped in data)
- GET /api/admin/client/list -> [{uuid,token,name,...}]
- POST /api/admin/ping/add {name,target,type:"icmp",interval:60,
  clients:[uuid...],default_on:true}; GET /api/admin/ping/
- POST /api/admin/settings/ {auto_discovery_key, private_site} (partial)
- Theme: POST /api/admin/upload/init {purpose:"theme",size,filename}
  -> {upload_id,chunk_size:5242880}; POST /api/admin/upload/chunk multipart
  upload_id+chunk_index+chunk_data; POST /api/admin/upload/merge {upload_id};
  GET /api/admin/theme/set?theme=Enhanced; GET /api/admin/theme/list
  (alt: POST /api/admin/theme/import {url} server-side download)
- Auto-discovery: POST /api/clients/register?name=X
  Authorization: Bearer <key>=12+ chars -> {uuid,token}
- Agent: komari-agent -e <panel base URL> -t <token>
  --disable-auto-update --disable-web-ssh
  (env AGENT_ENDPOINT/AGENT_TOKEN also supported)

## Local test results
- Server+install+login+2 clients+3 ping tasks+theme upload/set: OK.
- Agent reported basic info + live records (WS v2 /api/clients/v2/rpc): OK,
  but ONLY after unsetting http(s)_proxy env (proxy env silently broke it).
  Entrypoints unset proxy vars.
- ICMP ping tasks fired at 60s but failed locally:
  `listen ip4:icmp: socket: operation not permitted` (agent hardcodes
  pro-bing SetPrivileged(true), needs CAP_NET_RAW). Records stored as -1 /
  100% loss. Docker default cap set includes NET_RAW and images also
  `setcap cap_net_raw+ep` the agent, but if Altare/Cloady drop NET_RAW from
  the bounding set, three-network ICMP will show 100% loss; fallback would
  be tcp/http ping tasks (different semantics). Verify on first deploy by
  checking agent logs / ping records after ~70s.
- Panel at Altare root is public by default; set KOMARI_PRIVATE_SITE=1 to
  require login for viewing. Admin login is on the same public domain either
  way — use a strong password, consider 2FA in panel.
- Cloady agent traffic counts against its 10GB/mo: agent reports every 3s
  (small) + ping results; negligible vs proxy traffic, but panel polling
  from Cloady is outbound to Altare.
- Agent sees container metrics (host CPU model, container mem/disk as
  reported by OS), not platform quotas.
