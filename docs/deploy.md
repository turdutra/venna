# Deploying Venna on TrueNAS (Dockhand)

Placeholders to replace: `tank` (your pool), `<owner>` (your GitHub user), `<nas>` (the NAS address).
Paths and proxy details below are assumptions; check them against your setup.

## 0. Get the image

Once the repository is public on GitHub, every push to `main` builds `ghcr.io/<owner>/venna:latest`.
After the first successful run, open the package page (GitHub > your profile > Packages > venna >
Package settings) and set its visibility to **Public**, so the NAS can pull it without logging in.

Without GitHub, build on the NAS instead (TrueNAS shell, in a clone of the repository):

```sh
sudo docker build -t venna:local .
```

and use `image: venna:local` in the compose file.

## 1. A dataset for the data

TrueNAS UI: Datasets > `tank/apps` > Add Dataset `venna`. Then, in the TrueNAS shell:

```sh
sudo chown 568:568 /mnt/tank/apps/venna
sudo chmod 700 /mnt/tank/apps/venna
```

Venna keeps everything in `venna.db` and its write-ahead log `venna.db-wal` there. **Backup:** a periodic
snapshot task on this dataset (a snapshot holds both files consistently; copying only `venna.db` is not enough).

## 2. The stack

Dockhand: new stack `venna`, paste `compose.example.yml`, and create its `.env` from `.env.example`:

- `PUBLIC_URL`: the address phones and Homarr use (see step 3).
- `API_TOKEN`: make one in the TrueNAS shell with `openssl rand -hex 24`. Keep it in Dockhand's env, not in notes.
  Venna refuses to start with the example value `change-me`, and logs a warning when the token is empty
  (then the UI and API are open to anyone who can reach the port).
- `VENNA_DATA=/mnt/tank/apps/venna`, `VENNA_PORT` a free port (default 8095).
- LLM and scoring settings are optional; leave them empty to start.

Check it (TrueNAS shell):

```sh
sudo docker ps --filter name=venna
curl -s http://localhost:8095/health          # {"ok":true}
sudo docker logs --tail 20 venna              # "venna: serving on port 8080 ..."
```

## 3. HTTPS (needed to install it as an app on Android)

Pick one. Venna itself speaks plain HTTP; the proxy does TLS.

- **Tailscale** (private to your devices): on a machine in the tailnet that can reach the NAS,
  `tailscale serve --bg --https=443 http://<nas>:8095`, then `PUBLIC_URL=https://<machine>.<tailnet>.ts.net`.
  With the TrueNAS Tailscale app the command runs inside that app's container; check its docs.
- **Nginx Proxy Manager**: a proxy host `venna.<your-lan-domain>` to `http://<nas>:8095` with your
  certificate, websockets not needed. Keep it LAN-only (no public DNS or Cloudflare tunnel).

Restart the stack after changing `PUBLIC_URL`. Check: open `PUBLIC_URL`, log in with the token.
When `PUBLIC_URL` is `https://`, the login cookie is marked `Secure`: log in through that address, not through
plain `http://<nas>:8095` (the browser would not send the cookie there). "Log out" (top right) ends the session
and clears the phone app's offline copies.

Links Venna hands out (`/open/<id>?s=...`, in the UI, the widget and the served feeds) are signed with a secret
kept in the database; restoring an old snapshot keeps them valid, deleting `venna.db` invalidates them.

Install it as an app: on Android, Chrome menu > Install app; on iPhone, Share > Add to Home Screen.

## 4. Homarr widget

The widget lives in `homarr-widget/`. With the Homarr tooling in `~/projects/homarr`, validate, preview
and save it as with the other custom widgets (`scripts/widget.py`), using:

- source base URL: `PUBLIC_URL` (or the LAN address Homarr can reach), auth: bearer = `API_TOKEN`;
- icon: `PUBLIC_URL/icons/192.png`.

Alternatively, Homarr's built-in RSS widget can show any stream: `PUBLIC_URL/streams/<name>.rss`
(opening items still marks them read in Venna).

## 5. Optional extras

- `docker compose --profile rsshub up -d`: RSSHub, for sites without feeds. Subscribe in Venna to
  `http://rsshub:1200/<route>` (routes: docs.rsshub.app).
- `docker compose --profile gpu up -d`: Kev-4B on the NVIDIA GPU (~4.5 GB VRAM at Q8_0; the GTX 1660 has 6 GB
  and may be shared with Jellyfin). Then set `DECISIONS_URL=http://llama:8080/v1/systemone` and
  `DECISIONS_MODEL=kev-4b`. **Untested so far.**

## Rolling back

- **Software:** in the compose file, pin `image: ghcr.io/<owner>/venna:<date>-<sha>` of the last good build
  (tags are listed on the package page) and redeploy.
- **Data:** stop the stack, roll the dataset back to a snapshot (TrueNAS UI: Datasets > Snapshots), start it.
  Take a snapshot before upgrading: new versions migrate the database forward but not back.
- **Remove:** delete the stack in Dockhand; the dataset stays until you delete it.
