# Deploying KorouX on a Docker VPS

Target: **https://koroux.chaliyaboy.com**

```
Internet ──443/80──▶ caddy (HTTPS, auto certificates, security headers)
                       │  internal Docker network only
                       ▼
                     app :8000 (API + live engine + web dashboard)  ── volume koroux-data (/data: database, market cache)
```

## 1. Choose the VPS
- **Region matters.** Binance's futures API blocks some countries, including the **United States**, and
  returns HTTP 451 there. Pick a region it serves, such as **Mumbai (India)** or **Singapore**. If the API is
  blocked, the engine falls back to Binance's public archive, which lags by about a day. That's not good
  enough for trading.
- **Size:** 2 vCPU, 4 GB RAM and 25 GB disk is comfortable. (1 vCPU / 2 GB works, but slows the first cycle.)
- **OS:** Ubuntu 24.04 LTS or Debian 12.

## 2. Point the domain at the VPS
At the DNS provider for **chaliyaboy.com**, add:

| Type | Name | Value |
|---|---|---|
| A | `koroux` | your VPS IPv4 address |
| AAAA | `koroux` | your VPS IPv6 address (only if it has one) |

Check it before continuing: `dig +short koroux.chaliyaboy.com` must print the VPS IP.

## 3. Prepare the server (once)
```bash
# Docker Engine + Compose plugin (official convenience script)
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER        # log out and back in afterwards

# Firewall: SSH, HTTP (certificate challenge + redirect), HTTPS (TCP and UDP for HTTP/3)
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 443/udp
sudo ufw enable
```

## 4. Get the code and configure
```bash
git clone https://github.com/nearbyescape/R15.git koroux && cd koroux
cp .env.example .env
nano .env            # set ACME_EMAIL to your email; KX_DOMAIN is already koroux.chaliyaboy.com
```
Never commit `.env`; it's in `.gitignore`.

## 5. Start
```bash
docker compose up -d --build         # first build takes a few minutes
docker compose ps                     # app should become "healthy", then caddy starts
docker compose logs -f caddy          # watch the HTTPS certificate being issued
```
Caddy obtains the Let's Encrypt certificate automatically on first start and renews it before it expires.

## 6. Create the super admin
```bash
docker compose exec app python -m trader.live.admin create-superadmin <your-user-id>
```
Then open **https://koroux.chaliyaboy.com**, tick *Are you ready for the trade?* and sign in. From the
shield icon (admin page) you can create invite codes, add or disable users, and set the risk level.

## 7. Mobile app
The app already points at `https://koroux.chaliyaboy.com`.
```bash
cd mobile && npm ci
npx eas init            # writes your Expo project ID into app.json (needed for push notifications)
npx eas build -p android   # or -p ios (needs an Apple developer account)
```
Install the build, sign in, and tap **Enable notifications** to receive signals with the KorouX sound.

## Day-to-day operations
| Task | Command |
|---|---|
| Status / health | `docker compose ps` |
| Live logs | `docker compose logs -f app` |
| Update to the latest code | `git pull && docker compose up -d --build` |
| Invite from the shell | `docker compose exec app python -m trader.live.admin invite --note "Name"` |
| List users | `docker compose exec app python -m trader.live.admin users` |
| Reset a password | `docker compose exec app python -m trader.live.admin reset-password <user-id>` |
| Restart | `docker compose restart app` |

### Backups
The database (users, sessions, signals, settings) lives in the `koroux-data` volume. A safe, online backup:
```bash
docker compose exec app python -m trader.live.admin backup /data/koroux-$(date +%F).db
docker compose cp app:/data/koroux-$(date +%F).db ./backups/
```
Run it daily from cron, and copy the file off the server. To restore, stop the app, copy the file back to
`/data/live.db`, and start it again.

## Security checklist
- Use a strong super-admin password, and keep the user list to people you trust.
- The app port (8000) is never published. Only Caddy is reachable from the internet.
- Cookies are `Secure`, `HttpOnly` and `SameSite=Lax`. HSTS, a strict Content-Security-Policy, `nosniff`
  and frame-blocking headers are set by Caddy.
- Login failures lock a user ID or IP address for 15 minutes after 5 attempts. Client IPs come from Caddy
  through uvicorn's proxy-header handling and can't be spoofed by visitors.
- On the server: disable SSH password login (use keys) and keep it updated (`unattended-upgrades`).

## Troubleshooting
| Symptom | Cause / fix |
|---|---|
| Browser shows a certificate error, or the Caddy log says "challenge failed" | DNS isn't pointing at the VPS yet, or port 80/443 is blocked by the firewall or the provider's security group |
| Activity log: `live API unavailable … using public archive` | The VPS region is blocked by Binance (HTTP 451). Move to an allowed region (step 1) |
| Charts say the engine is warming up | The first cycle is still running (more data to fetch on a fresh volume). Wait a minute |
| `docker compose up` fails pulling images with 429 | Docker Hub anonymous rate limit. Wait, or run `docker login` |
| Locked out of every admin account | `docker compose exec app python -m trader.live.admin reset-password <id>` |
