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

Dockhand: new stack `venna`, paste `compose.example.yml`, and set these in the stack's env editor
(or a `.env` next to it, from `.env.example`). The stack refuses to start without the first two:

- `PUBLIC_URL`: the address phones and Homarr use (see step 3).
- `API_TOKEN`: make one in the TrueNAS shell with `openssl rand -hex 24`. Keep it in Dockhand's env, not in notes.
  It is asked once on the setup page, then used by Homarr, MCP clients and the API (not for logging in).
  Venna refuses to start with the example value `change-me`.
- `VENNA_DATA=/mnt/tank/apps/venna`, `VENNA_PORT` a free port (default 8095).

Everything else is set later in the web UI under **Settings**: how often feeds are polled, how long items are
kept, the LLM that writes your taste profile, and the judge for "For you". Settings are kept in the database
(so dataset snapshots cover them, API keys included) and apply without a restart.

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

Restart the stack after changing `PUBLIC_URL`. Check: open `PUBLIC_URL`. The first visit shows the setup page:
enter `API_TOKEN` (proof that you own this Venna) and choose a username and a password of 10 characters or more.
From then on you log in with those; Settings > Account changes them (and logs out other devices). After 10 wrong
passwords in 10 minutes, logins from browsers that never logged in pause for the rest of those 10 minutes; a browser
that has logged in before keeps a counter of its own, so strangers cannot lock you out.
When `PUBLIC_URL` is `https://`, the login cookie is marked `Secure`: log in through that address, not through
plain `http://<nas>:8095` (the browser would not send the cookie there). Venna answers only requests addressed to the
host in `PUBLIC_URL`, an IP address or `localhost` (this stops DNS-rebinding pages); other names get 421.
"Log out" (top right) clears this browser's session and offline copies; Settings > Account > "Log out everywhere" ends
every session on every device (do that if a phone is lost).

**Forgotten password:** stop the stack, then in the TrueNAS shell
`sudo docker run --rm -v /mnt/<pool>/apps/venna:/data ghcr.io/turdutra/venna:latest reset-account`, start the stack
and run the setup page again with `API_TOKEN`. Feeds, items and settings stay. Old sessions do not come back: they are
signed with the old password's hash.

**What the API token can do:** read items, feeds and streams, mark read, save, vote, add and refresh feeds, and MCP.
Deleting, editing streams, settings, the account, OPML import and anything that spends the LLM budget need a browser
login. `API_TOKEN` must be 24 characters or more; Venna refuses to start otherwise.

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

## 5. MCP clients

Venna speaks MCP (Streamable HTTP) at `PUBLIC_URL/mcp`, with `API_TOKEN` as bearer token. Tools: `list_items`
(views unread, for_you, starred, liked, all; by stream, feed or search), `get_item`, `mark_read`, `star`, `vote`,
`list_feeds`, `list_streams`, `subscribe` (a feed or a website, public addresses only). MCP cannot unsubscribe,
delete or change settings. Unsaving, removing a vote or marking an old item unread lets normal retention delete it,
after two days of grace (enough to undo a mistake in the web UI).

Feed text reaches the model, and feed authors are strangers: let your client ask before each `subscribe` call
(Claude Code asks by default; do not add Venna's tools to an auto-approve list), since any address the model chooses
could carry what it has read to someone else's server.

Claude Code:

```sh
claude mcp add --transport http venna https://<PUBLIC_URL host>/mcp --header "Authorization: Bearer <API_TOKEN>"
```

OpenCode (`opencode.json`):

```json
{ "mcp": { "venna": { "type": "remote", "url": "https://<PUBLIC_URL host>/mcp",
  "headers": { "Authorization": "Bearer <API_TOKEN>" } } } }
```

## Rolling back

- **Software:** in the compose file, pin `image: ghcr.io/<owner>/venna:<date>-<sha>` of the last good build
  (tags are listed on the package page) and redeploy.
- **Data:** stop the stack, roll the dataset back to a snapshot (TrueNAS UI: Datasets > Snapshots), start it.
  Take a snapshot before upgrading: new versions migrate the database forward but not back.
- **Remove:** delete the stack in Dockhand; the dataset stays until you delete it.
