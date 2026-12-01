# Deploying KorouX on the shared Docker VPS

Target: **https://koroux.chaliyaboy.com**, on the same VPS as **nearbyescape**, **bharatedit** and **xahoo**.

KorouX is built to be a quiet neighbour on that server:
- **No ports 80/443.** It doesn't touch the ports your other sites use. The app listens only on
  `127.0.0.1:8015`, which the internet can't reach directly.
- **Your existing reverse proxy** adds one more site, `koroux.chaliyaboy.com`, pointing to that port, and
  issues its HTTPS certificate like it does for the others.
- **Separate everything:** its own Compose project (`koroux`), container (`koroux-app`), network and volume,
  so there are no name clashes with the other apps.
- **Resource limits:** 1.5 GB RAM and 1.5 CPU, so it can't starve the other sites.
- **Self-contained security headers:** the app sets them itself (CSP, HSTS, frame-blocking, nosniff), so
  they hold whichever proxy sits in front.

```
Internet ──443──▶ your existing proxy ──┬─▶ nearbyescape
                  (nginx / NPM /        ├─▶ bharatedit
                   Traefik / Caddy)     ├─▶ xahoo
                                        └─▶ 127.0.0.1:8015 ─▶ koroux-app (API + engine + dashboard)
                                                                 └─ volume koroux_koroux-data (/data)
```

## 1. Check the VPS region
Binance's futures API blocks some countries, including the **United States** (HTTP 451). If your VPS is
there, the engine falls back to Binance's public archive, which lags by about a day and is not usable for
trading. **Mumbai** or **Singapore** work.

You can check from the VPS:
```bash
curl -s -o /dev/null -w "%{http_code}\n" "https://fapi.binance.com/fapi/v1/ping"
```
`200` means it's fine; `451` or `403` means the region is blocked.

## 2. DNS
At the DNS provider for **chaliyaboy.com**, add an **A record**: `koroux` → the VPS's IPv4 address (and an
AAAA record if the other sites use IPv6). Check it with `dig +short koroux.chaliyaboy.com`.

## 3. Get the code and start KorouX
```bash
cd /opt                                    # or wherever your other apps live
git clone https://github.com/nearbyescape/R15.git koroux && cd koroux
cp .env.example .env                       # KX_DOMAIN is set; change KX_PORT if 8015 is already used
docker compose up -d --build
docker compose ps                          # koroux-app should become "healthy"
curl -s http://127.0.0.1:8015/api/health   # {"ok":true,...}
```
To see whether 8015 is free first: `ss -ltn | grep 8015` (no output = free).

## 4. Add the site to your existing reverse proxy
Find out which proxy serves your other sites (read-only, changes nothing):
```bash
bash deploy/detect-proxy.sh
```
Then follow the matching option. Each one adds **only** the KorouX site; the other sites are untouched.

### A. nginx on the host (with certbot)
```bash
sudo cp deploy/nginx/koroux.chaliyaboy.com.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/koroux.chaliyaboy.com.conf /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d koroux.chaliyaboy.com          # HTTPS certificate + redirect
```
If your nginx has no `sites-available` folder, copy the file into `/etc/nginx/conf.d/` instead.

### B. Nginx Proxy Manager (web UI, usually on port 81)
**Hosts → Proxy Hosts → Add Proxy Host:**
- **Domain:** `koroux.chaliyaboy.com`
- **Scheme:** `http`
- **Forward hostname/IP:** `koroux-app`
- **Port:** `8000`
- **Websockets Support:** on
- **Block Common Exploits:** on

**SSL tab:** request a new Let's Encrypt certificate, and turn on Force SSL and HTTP/2.

Then connect NPM to KorouX's network once (find the container name with `docker ps`):
```bash
docker network connect koroux <your-npm-container>
```
If you prefer not to share networks, forward to the Docker host instead: `172.17.0.1`, port `8015`. In that
case, also change the port line in `docker-compose.yml` from `127.0.0.1:` to `172.17.0.1:`.

### C. Traefik
```bash
docker compose -f docker-compose.yml -f deploy/compose.traefik.yml up -d --build
```
If yours differ, set `TRAEFIK_NETWORK`, `TRAEFIK_ENTRYPOINT` and `TRAEFIK_CERTRESOLVER` in `.env`. You can
read the right values with `docker inspect <traefik-container>`.

### D. nginx-proxy + acme-companion
```bash
docker compose -f docker-compose.yml -f deploy/compose.nginx-proxy.yml up -d --build
```
Set `NGINX_PROXY_NETWORK` in `.env` if the proxy's network isn't named `nginx-proxy`.

### E. Caddy
Add the block from `deploy/caddy-site.txt` to your existing Caddyfile and reload Caddy.

### F. Apache
```bash
sudo a2enmod proxy proxy_http proxy_wstunnel headers
```
Then create a virtual host for `koroux.chaliyaboy.com` containing:
```apache
ProxyPreserveHost On
RewriteEngine On
RewriteCond %{HTTP:Upgrade} =websocket [NC]
RewriteRule ^/ws$ ws://127.0.0.1:8015/ws [P,L]
ProxyPass / http://127.0.0.1:8015/
ProxyPassReverse / http://127.0.0.1:8015/
RequestHeader set X-Forwarded-Proto "https"
```
Finally, run `sudo certbot --apache -d koroux.chaliyaboy.com`.

## 5. Create the super admin
```bash
docker compose exec app python -m trader.live.admin create-superadmin <your-user-id>
```
Open **https://koroux.chaliyaboy.com**, tick *Are you ready for the trade?* and sign in. The shield icon opens
the admin page, where you create invite codes, add or disable users, and set the risk level.

## 6. Android app
The app already points at `https://koroux.chaliyaboy.com`. Build the APK with the **Android APK** GitHub
Actions workflow and install it on the phone; the steps are in [ANDROID.md](ANDROID.md).

There's nothing to set up on the server. Phone alerts use a long-lived `/ws` WebSocket in signals-only mode;
the nginx config here already keeps it open (a 1-hour read timeout, and the app pings every 30 s). In Nginx
Proxy Manager, turn on **Websockets Support** for the host.

## Day 1: going live
1. On the VPS: `git pull && docker compose up -d --build`.
2. Open the web **Admin** page. The **Go-live status** card must have no red item. *Market data* must say
   `binance-futures-live`; *Engine cycle* turns green after the first 4h cycle (00, 04, 08, 12, 16, 20 UTC).
3. Install the latest APK on every phone, sign in, **Enable notifications**, allow *unrestricted battery*, and
   tap **Send test alert** with the phone locked. *Phone alerts* and *Signal delivery* then turn green.
4. Optional: **Fresh start** to begin the paper account (and the promise tracking) from today.
5. Keep the platform risk level at **Standard**: the expected ranges were measured at that level.

The same card then answers *"is the system keeping its promise?"*: the live paper account since the fresh start
against the tested ranges (trades per week, 4-week return, worst fall, win rate). The ranges come from
`python -m trader promise-build` (stored in `backend/trader/live/models/expected.json`); rebuild them only after
changing the system.

## Day-to-day
Run these from the `koroux` folder; they only affect KorouX.

| Task | Command |
|---|---|
| Status | `docker compose ps` |
| Logs | `docker compose logs -f app` |
| Update | `git pull && docker compose up -d --build` |
| Restart | `docker compose restart app` |
| Invite from the shell | `docker compose exec app python -m trader.live.admin invite --note "Name"` |
| Fresh start (clear all open trades) | Admin page → **Fresh start**, type `FRESH START` |
| Users / reset password | `docker compose exec app python -m trader.live.admin users` · `... reset-password <id>` |

**Backups:** a safe online copy of the database (users, sessions, signals, settings):
```bash
mkdir -p backups
docker compose exec app python -m trader.live.admin backup /data/koroux-$(date +%F).db
docker compose cp app:/data/koroux-$(date +%F).db ./backups/
```

## Empty server instead?
On a VPS where nothing uses ports 80/443, KorouX can bring its own Caddy with automatic HTTPS:
```bash
docker compose --profile standalone up -d --build     # needs ACME_EMAIL in .env
```
**Don't use this on the shared VPS**: it would try to take ports 80/443 from your other sites.

## Troubleshooting
| Symptom | Fix |
|---|---|
| `502 Bad Gateway` from your proxy | Is `koroux-app` healthy (`docker compose ps`)? Does the proxy forward to the right place: `127.0.0.1:8015` for host proxies, `koroux-app:8000` for containers on the `koroux` network? |
| Page loads but shows "ENGINE OFF" | WebSocket upgrade not passed through: turn on *Websockets Support* (NPM), or use the provided nginx/Apache config |
| `bind: address already in use` for 8015 | Set another `KX_PORT` in `.env`, update your proxy, then `docker compose up -d` |
| Activity log: `live API unavailable … using public archive` | The VPS region is blocked by Binance (section 1) |
| Charts say the engine is warming up | The first cycle is still running on a fresh volume. Wait a minute |
| Locked out | `docker compose exec app python -m trader.live.admin reset-password <id>` |
