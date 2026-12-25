<p align="center"><img src="assets/venna-logo.png" alt="Venna" width="160"></p>

# Venna

A self-hosted feed reader written in [Blood](https://github.com/anomalyco/blood). It collects RSS and Atom
feeds, combines them into streams you can subscribe to anywhere, keeps read state in sync across every
device and reader, and learns what you like from your 👍/👎 votes.

> [!WARNING]
> Blood is pre-alpha, and its TLS is unaudited.

Venna speaks **TLS 1.3 only**. Feeds from servers that only offer TLS 1.2 (a minority; e.g. hnrss.org and
xkcd.com in December 2026) fail with a clear message. All dependencies are Blood's own packages. Run Venna on a trusted network (LAN or Tailscale);
> do not expose it to the internet.

Security measures, in short: token login with an HMAC session cookie (`SameSite=Lax`, `Secure` over https),
cross-site write checks, a strict Content-Security-Policy, signed `/open` links, limits on what one feed can
store, public-only fetching for addresses Venna did not get from you (links advertised by pages, LLM suggestions),
and a hardened container (non-root, read-only filesystem, no capabilities).

## What it does

- **Feeds**: RSS 2.0, RSS 1.0 (RDF) and Atom, including Latin-1/Windows-1252 feeds. Paste a site address
  and Venna finds its feed. OPML import and export. A Browse page of ~540 curated, working feeds by topic
  and country (mostly from [awesome-rss-feeds](https://github.com/plenaryapp/awesome-rss-feeds), CC0). Each comes with
  tested settings: a clean name, a category, cleanup rules and pictures (from the article page when the feed has none).
- **Per-feed settings**: your own name, one category, which text to show, pictures and comment links
  on or off, keyword filters and a poll interval. The Feeds page filters by category, and a feed added
  there starts in that category.
- **Read by stream**: the start page shows your streams with their newest titles; open one to read all of
  it or one of its feeds. All items, Saved, Liked and single feeds are one step away.
- **Hide per device**: hide feeds, whole categories or streams on one phone or browser (Settings) without
  unsubscribing; a stream hides by itself when all its feeds are hidden.
- **Cleanup rules**: an LLM looks at a few items of a feed and proposes rules (cut " - Site name" from
  titles, drop sponsored posts, take the link from another field, ...). You preview and approve them;
  Venna applies them on every fetch.
- **Sites without RSS**: an LLM reads an outline of the page and proposes CSS selectors for its
  articles; after a preview, the page is followed like a feed (Venna's own HTML parser).
- **Streams**: named combinations of feeds with optional keyword filters, served as RSS and Atom at
  `/streams/<name>.rss`. Pick feeds by hand, or whole categories (feeds added to them later join too).
  The same story from several feeds shows once.
- **Synced read state**: every link Venna hands out goes through `/open/<id>`, which marks the item read
  and redirects to the article, so opening an item in Homarr, a phone reader or the web UI reads it everywhere.
- **Taste**: thumbs up/down on any item. An LLM writes an editable taste profile from your votes; a
  decision model (e.g. TypeSafe Jev via OpenRouter, or Kev-4B on your own GPU) or an LLM scores new items
  against it, and **For you** shows the best ones. Each stream can have its own profile, written from the
  votes on its own feeds and used for that stream's For you; a general profile covers the rest.
- **Feed addresses stay private**: a feed address can hold a secret token, so no LLM or agent ever sees
  one. Prompts, MCP replies, answers to the API token and served streams are redacted of every
  secret-looking part of every feed address. A feed is private when you say so or when its address could
  hold a key (Auto): agents and public streams get none of its links, and opening one of its items from
  outside Venna asks you to be logged in.
- **Web app**: a server-rendered reader that installs on phones (manifest, offline copy, icons).
- **Homarr**: a custom widget with tabs per stream or feed, thumbnails, votes and synced opening
  (`homarr-widget/`).
- **MCP server**: AI clients (Claude, OpenCode, ...) can list and search items, read them, mark read, save,
  vote and subscribe (public addresses) through `/mcp`, with the API token (see [docs/deploy.md](docs/deploy.md#5-mcp-clients)).
- **Extras**: item thumbnails, Hacker News points and top comments, feed suggestions from an LLM
  (each one fetched and checked before it is shown).

## Run it

```sh
cp compose.example.yml compose.yml
cp .env.example .env        # set PUBLIC_URL and API_TOKEN
docker compose up -d
```

Then open `PUBLIC_URL`: the first visit asks for the API token and creates your username and password. Step-by-step instructions (TrueNAS, HTTPS, Homarr) are in
[docs/deploy.md](docs/deploy.md). Everything else (polling, retention, the LLM, the judge) is set in the
web UI under Settings.

The image is built by GitHub Actions on every push to `main` and weekly: `ghcr.io/turdutra/venna:latest`.

## Develop

You need Blood 0.0.20 and Clang.

```sh
blood pkg fetch
blood check && blood test
blood build venna.main -o venna
PUBLIC_URL=http://localhost:8080 API_TOKEN=dev-token-0123456789abcdef DATA_DIR=./data ./venna serve
./venna read https://example.com/feed # print a feed in the terminal
```

- `docker build --target test .` builds and runs every test; `tests/image.sh IMAGE` smoke-tests an image.
- `blood bench` and `venna bench-db PATH` measure performance; see [docs/performance-2026-12.md](docs/performance-2026-12.md).
- `tests/fake_models.py` stands in for the decision and chat APIs, to try scoring without an API key.
- Icons are generated from `assets/venna-logo.png` by `tools/make_icons.py`; the curated list by
  `tools/make_curated.py`, which keeps only feeds Venna itself could read
  (`tools/data/venna_check.tsv`: TLS 1.2-only servers and feeds over 8 MB are left out).

## Layout

| File | What it holds |
|---|---|
| `feed.blood`, `dates.blood` | Feed parser and date handling |
| `store.blood`, `dedup.blood` | SQLite storage (bsqlite), retention, cross-feed duplicates |
| `fetch.blood`, `discover.blood` | Downloading, feed discovery, curated list, OPML |
| `app.blood`, `server.blood` | Settings, poller, HTTP API |
| `ui.blood`, `pwa.blood`, `widget.blood`, `export.blood` | Web UI, phone app, Homarr data, served feeds |
| `profile.blood`, `scoring.blood`, `llm.blood` | Taste profile, scoring, model clients |
| `models.blood` | the model lists on the Settings page |
| `config.blood`, `security.blood` | Settings page storage, account and sessions, signed links |
| `mcp.blood` | MCP server |
| `privacy.blood` | Secret parts of feed addresses, link cleaning, redaction |
| `recipe.blood` | Per-feed cleanup rules and the LLM prompt for them |
| `html.blood`, `page.blood` | HTML parser and CSS selectors; feeds from web pages |
| `hn.blood` | Hacker News comments |

## License

[MIT](LICENSE). The curated feed list comes from
[plenaryapp/awesome-rss-feeds](https://github.com/plenaryapp/awesome-rss-feeds) (CC0-1.0).
