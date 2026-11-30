#!/usr/bin/env bash
# Read-only: shows what already serves ports 80/443 on this VPS, so you can pick the matching KorouX setup.
set -u
echo "== Processes listening on 80/443 =="
sudo ss -ltnp '( sport = :80 or sport = :443 )' 2>/dev/null || ss -ltn '( sport = :80 or sport = :443 )'
echo
echo "== Docker containers publishing ports =="
docker ps --format '  {{.Names}}\t{{.Image}}\t{{.Ports}}' 2>/dev/null | grep -E ':(80|443|81)->' || echo "  (none on 80/443)"
echo
echo "== Docker networks (a reverse-proxy network is often called proxy, web, traefik or nginx-proxy) =="
docker network ls --format '  {{.Name}}' 2>/dev/null
echo
img=$(docker ps --format '{{.Image}}' 2>/dev/null | tr '\n' ' ')
echo "== Likely setup =="
case "$img" in
  *nginx-proxy-manager*|*jc21*)  echo "  Nginx Proxy Manager  -> docs/DEPLOY.md, section 'Nginx Proxy Manager'";;
  *traefik*)                     echo "  Traefik              -> deploy/compose.traefik.yml";;
  *nginxproxy/nginx-proxy*|*jwilder*) echo "  nginx-proxy + acme   -> deploy/compose.nginx-proxy.yml";;
  *caddy*)                       echo "  Caddy (container)    -> deploy/caddy-site.txt";;
  *)
    if pgrep -x nginx >/dev/null 2>&1; then echo "  nginx on the host    -> deploy/nginx/koroux.chaliyaboy.com.conf";
    elif pgrep -x caddy >/dev/null 2>&1; then echo "  Caddy on the host    -> deploy/caddy-site.txt";
    elif pgrep -x apache2 >/dev/null 2>&1 || pgrep -x httpd >/dev/null 2>&1; then echo "  Apache on the host   -> docs/DEPLOY.md, section 'Apache'";
    else echo "  Nothing obvious on 80/443 -> standalone mode: docker compose --profile standalone up -d --build"; fi;;
esac
