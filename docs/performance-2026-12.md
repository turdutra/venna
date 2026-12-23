# blood_rss performance (2026-12-23)

Machine: the NAS dev container (Ryzen 7 2700X, 16 threads), blood 0.0.19, release build.
Database for the HTTP and query numbers: a copy of the dev database plus synthetic data,
**56 feeds, 50,230 items (15k unread), 7 streams**, 20 MB. That is roughly 4x what a year of the
current real feeds would keep with the 60-day pruning, so it is a stress size, not a typical one.

How to reproduce:
- `blood bench` (micro-benchmarks in `bench_rss.blood`; baseline saved as `baseline`, compare with `--compare baseline`)
- `blood_rss bench-db PATH` times each query the pages run and prints bsqlite's access path for raw SQL variants
- seed + load scripts used here: `tests/perf/seed.py` (synthetic items) and `tests/perf/load.py` (multi-process keep-alive load)

## Micro-benchmarks (median per call, -O3)

| Operation | Time |
|---|---|
| Parse 100-item RSS 2.0 feed (~60 KB, HTML descriptions) | 139 us (~0.4 GB/s) |
| Parse 100-entry Atom feed (XHTML content) | 109 us |
| Parse 6 dates in mixed formats | 1.15 us |
| HTML description to plain text | 0.84 us |
| Render 100-item stream as RSS | 63 us |
| Encode 100 items as API JSON | 38 us |

Feed handling is CPU-negligible; time goes to the network and the database.

## HTTP, before and after the database work (50k items)

| Endpoint | Before (1 client) | After (1 client) | After (16 clients) |
|---|---|---|---|
| `/health` (no database) | 0.2 ms, 4.9k/s | 0.2 ms | 31k/s |
| `GET /api/items?limit=50` | 38 ms, 22/s | 4.7 ms, 217/s | 257/s |
| `GET /api/items?stream=1` | 34 ms, 25/s | 2.6 ms, 415/s | 518/s |
| `GET /api/widget` (Homarr) | 580 ms, 1.8/s | 49 ms, 24/s | 24/s |
| `GET /` reader page | 361 ms, 2.8/s | 7.6 ms, 141/s | 162/s |
| `GET /?stream=1` | 357 ms | 5.8 ms, 188/s | 299/s |
| `GET /feeds` | 31 ms | 0.7 ms, 1.5k/s | 4.1k/s |
| `GET /streams/<slug>.rss` (100 items) | 36 ms | 26 ms, 42/s | 42/s |
| `GET /open/<id>` (write + redirect) | | 5.9 ms, 166/s | 176/s |
| `POST /api/items/<id>/vote` (write) | | 5.5 ms, 189/s | 193/s |

Other: memory 11 MB idle, 31 MB after a poll round, **42 MB after the load runs (was 176 MB)**;
startup 88 ms before the work, 118-148 ms after (includes the unread recount); binary 8 MB.
No request errors in any run.

All database access goes through one mutex, so database-bound endpoints do not scale with
concurrent clients: throughput stays flat and latency grows with the queue. With the queries
now at 1-50 ms that is fine for one household.

## What was slow, and why (bsqlite 0.1.0 planner behaviour, measured)

| Query shape | Access path | Time at 50k rows |
|---|---|---|
| `ORDER BY published DESC LIMIT 50` | full table scan + top-k (never walks an index in order) | 10 ms bare, 37 ms with all columns + join |
| `WHERE published > 1798000000 ORDER BY ... LIMIT 50` (bound literal or `?`) | index range | 0.9 ms |
| `WHERE published > (SELECT max(published) ...)` | full scan | 23 ms |
| `WHERE feed_id = 1` | index lookup | 0.17 ms |
| `WHERE feed_id IN (1, 3)` | **full scan** | 13 ms |
| `feed_id = 1 UNION ALL feed_id = 3` | two index lookups | 0.24 ms |
| `WHERE id IN (...15 ids...)` | **full scan** | 25 ms |
| `count(*) WHERE read = 0` | full scan (an index does not help, `INDEXED BY` is slower) | 12-15 ms |

Changes made:
1. **Windowed listing**: the newest items are fetched with `published >= now - 2 days`, widened to
   8, 32, 128 days and then everything until the page is full (`ItemQuery.now`). Items are never
   dated in the future (capped at fetch time), so `now` is a safe upper bound. A test checks that
   windowed and unwindowed results are identical, including deep pages.
2. **Streams and single feeds as `UNION ALL` of per-feed queries**, each with its own
   `ORDER BY ... LIMIT offset+limit`, using a new index `(feed_id, read, published)`.
3. **Keyword filters in SQL** (`title LIKE ? ESCAPE '\'`, same case-insensitive ASCII rule as before),
   so `LIMIT` applies. A filtered stream with rare matches went from 107 ms to 0.5 ms.
4. **Unread counters**: `feeds.unread`, kept exact by triggers on `items` (insert, delete, read
   change) and recounted at startup with one grouped scan in one transaction. Total and per-stream
   counts are sums over ~50 feed rows (0.06-0.09 ms instead of 15-60 ms).
   Approximate by design: streams with keyword filters count up to 100 ("100+"), and the
   "For you" count covers the newest 100 matches.
5. Feed names come from a small map instead of a join in every query.

## Remaining limits

- Each write (read, vote, `/open`) is a durable commit, about 5-6 ms; writes are serialized.
- Search scans everything (5 ms at 50k items; `LIKE` on title and summary).
- The widget runs one query per tab: ~49 ms with 8 tabs of large synthetic streams.
- An exported stream of 100 items from 10 large feeds: 26 ms.
- A first start on a database from before this change builds the new index once (~1.2 s at 50k items).

## After the security and performance review (2026-12-23, Blood 0.0.20)

The measurable effects of the review fixes, on the reviewer's test databases
(`p2`: 50k items, 25 unread, ~3,900 cross-feed duplicates, i.e. a reader who is caught up):

| Operation | Before | After |
|---|---|---|
| `/open/<id>` (mark read + redirect) | ~140 ms | 1.6 ms median |
| `GET /api/widget` | 182 ms | 13 ms |
| `GET /?starred=1` | 111 ms | 1.9 ms (API) |
| Repeat poll of 56 feeds (reviewer, with six parallel lanes) | 32.7 s | 3.4 s |
| Importing 200 feeds from OPML (reviewer) | 3-22 s | 15 ms |
| Hacker News comments (two requests in parallel; 5-minute cache) | ~2 s | ~1.3 s first, 16 ms cached |
| `/health` with all 8 workers busy | timed out | 0.5 ms (served by the event loop) |

Also: unchanged feeds answer 304 to conditional requests (ETag / Last-Modified), downloads ask for gzip,
and a server's `Retry-After` pauses that feed.

Tried and rejected: running one query per feed and merging in Blood instead of one `UNION ALL` (review
finding 25). Measured on the same database in alternating runs, it was 10-15% *slower* (stream list 15-16 ms vs
13.7 ms, widget 31-34 ms vs 28-30 ms): bsqlite's cost per statement outweighs the smaller sort.

Micro-benchmarks moved to Blood 0.0.20 together with code changes (UTF-8 pre-check for Latin-1 feeds, an HMAC
per served link), so the two cannot be separated: 100-item RSS parse 121 -> 147 us, render 62 -> 88 us. The
baseline was saved again.
