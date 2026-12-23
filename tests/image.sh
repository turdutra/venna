#!/bin/sh
# Smoke test of a built image: starts it, checks health, login page, manifest and a feed export,
# then stops it. Usage: tests/image.sh IMAGE
set -eu
image="$1"
name="venna-smoke-$$"
docker run -d --name "$name" -p 127.0.0.1:18980:8080 -e API_TOKEN=smoke -e PUBLIC_URL=http://localhost:18980 "$image" >/dev/null
trap 'docker logs "$name" | tail -20; docker rm -f "$name" >/dev/null' EXIT
for _ in $(seq 60); do curl -fsS http://127.0.0.1:18980/health >/dev/null 2>&1 && break; sleep 1; done
curl -fsS http://127.0.0.1:18980/health | grep -q '"ok":true'
curl -fsS http://127.0.0.1:18980/login | grep -q 'Venna'
curl -fsS http://127.0.0.1:18980/manifest.webmanifest | grep -q '"name": "Venna"'
test "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:18980/api/feeds)" = 401
curl -fsS -H 'Authorization: Bearer smoke' http://127.0.0.1:18980/api/opml | grep -q '<opml'
docker exec "$name" venna --health
# No curl in the image: Venna does its own downloads (TLS 1.3 only).
if docker exec "$name" sh -c 'command -v curl' >/dev/null 2>&1; then echo "curl should not be in the image"; exit 1; fi
echo "image smoke test passed"
