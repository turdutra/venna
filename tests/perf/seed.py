"""Fill a Venna database with synthetic feeds/items for load tests: python seed.py DB N_FEEDS N_ITEMS"""
import sqlite3, sys, random, time
db, nf, ni = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
random.seed(1)
c = sqlite3.connect(db)
now = int(time.time())
desc = "<p>Guardian political correspondent <strong>Andrew Sparrow</strong> is answering your questions about the latest news.</p><p>Chris Philp has been tweeting this morning about migrants.</p>"
feed_ids = []
for f in range(nf):
    cur = c.execute("INSERT OR IGNORE INTO feeds (url, title, site, added, last_fetch) VALUES (?, ?, ?, ?, ?)",
                    (f"https://bench{f}.test/feed.xml", f"Bench feed {f}", f"https://bench{f}.test/", now, now))
    feed_ids.append(c.execute("SELECT id FROM feeds WHERE url = ?", (f"https://bench{f}.test/feed.xml",)).fetchone()[0])
rows = []
for i in range(ni):
    fid = random.choice(feed_ids)
    rows.append((fid, f"bench-{i}", f"Bench headline number {i} about {random.choice(['Ukraine','quantum','football','Brazil','climate'])}",
                 f"https://bench.test/{i}", desc, now - random.randint(0, 60 * 86400), now,
                 1 if random.random() < 0.7 else 0, 1 if random.random() < 0.01 else 0,
                 random.choice([0] * 18 + [1, -1]), random.randint(0, 100) if random.random() < 0.5 else -1))
c.executemany("INSERT OR IGNORE INTO items (feed_id, key, title, link, summary, published, fetched, read, starred, vote, score) VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
for s in range(5):
    c.execute("INSERT OR IGNORE INTO streams (slug, name) VALUES (?, ?)", (f"bench-{s}", f"Bench {s}"))
    sid = c.execute("SELECT id FROM streams WHERE slug = ?", (f"bench-{s}",)).fetchone()[0]
    for fid in random.sample(feed_ids, 10):
        c.execute("INSERT OR IGNORE INTO stream_feeds (stream_id, feed_id) VALUES (?, ?)", (sid, fid))
c.commit()
print("feeds", c.execute("select count(*) from feeds").fetchone()[0], "items", c.execute("select count(*) from items").fetchone()[0],
      "unread", c.execute("select count(*) from items where read=0").fetchone()[0], "streams", c.execute("select count(*) from streams").fetchone()[0])
