# SPEC: Reading Map

Paste this into your assistant with the first prompt in [prompts.md](prompts.md).
Edit it first: your senders, your number of clusters.

## One sentence

Every newsletter, paper and essay from my inbox in one local store, embedded,
clustered and drawn as a 2D map where related ideas sit together and the gaps
between them are visible.

## Inputs

- An mbox export of my inbox (or one folder or label)
- `sources.json`: the sender addresses that count as reading
- Sample data: `sample-data/inbox.mbox` (45 invented emails, 40 reading),
  `sample-data/sources.json`, `sample-data/answer-key.json` (topics, bridges,
  the planted gap)

## Outputs

- `reading.db`: SQLite, `items(id, message_id, title, source, date, body,
  embedding, cluster)` and `skipped(message_id, sender, subject)`
- `clusters.md`: each cluster with its 5 most typical words and its titles
- `map.html`: one dot per item, colored by cluster, title and source on hover,
  a dashed line between the centers of each gap pair. Self-contained
- `gaps.md`: the bridge items (smallest margin first) and the gap pairs

## Out of scope

- Reading the mail server directly. I export by hand
- Summaries of items
- Recommendations of new things to read

## Constraints

- Runs where: local only. Embeddings from `nomic-embed-text` through Ollama on
  localhost
- Python 3.10+, standard library (`mailbox`, `email`, `sqlite3`) and numpy
- Embed `"search_document: " + title + "\n\n" + body`, after cleaning
- Cosine similarity on unit-length vectors everywhere
- k-means: k from the command line, 10 random starts, keep the lowest inertia
- Margin of an item: similarity to its nearest cluster center minus similarity
  to its second nearest. Bridges are the 8 items with the smallest margin. A
  gap is a pair of clusters with no item whose margin is below 0.15 and whose
  two nearest centers are that pair
- `reading.db` and my own mbox are in `.gitignore`

## Milestones

### M1: Ingest
- Build: `ingest.py MBOX --sources sources.json`
- Acceptance check:
  `python ingest.py sample-data/inbox.mbox --sources sample-data/sources.json`
  prints `40 new, 5 skipped`. Running it again prints `0 new, 40 already stored,
  5 skipped`, and `sqlite3 reading.db "select count(*) from items"` prints `40`

### M2: Clean
- Build: decode each body, cut everything from the footer rule down
- Acceptance check:
  `sqlite3 reading.db "select count(*) from items where lower(body) like '%unsubscribe%' or body like '%=20%'"`
  prints `0`, and
  `sqlite3 reading.db "select min(length(body)), max(length(body)) from items"`
  prints two numbers between 900 and 1600

### M3: Embed and neighbors
- Build: `embed.py`, and `check.py neighbours` that compares against
  `answer-key.json`
- Acceptance check:
  `sqlite3 reading.db "select count(*) from items where embedding is not null"`
  prints `40`, and `python check.py neighbours` prints
  `nearest neighbour same topic: N/35` with N at least 32

### M4: Cluster
- Build: `cluster.py --k 5`, `clusters.md`, `check.py clusters`
- Acceptance check: `python cluster.py --k 5` prints 5 clusters with sizes that
  add up to 40, and `python check.py clusters` prints `purity N/35` with N at
  least 30

### M5: Map
- Build: `map.py`: PCA to 2D, `map.html`
- Acceptance check: `grep -c 'class="dot"' map.html` prints `40`, and
  `grep -cE 'src="http|href="http' map.html` prints `0`

### M6: Bridges and gaps
- Build: `gaps.py` writes `gaps.md`, `check.py bridges` and `check.py gaps`
- Acceptance check: `python check.py bridges` prints
  `planted bridges among the 8 most in-between items: N/5` with N at least 3.
  `python check.py gaps` prints `fermentation + local-ai: gap` and
  `cycling + sleep: not a gap`

## Done means

- [ ] Every acceptance check passes on sample-data/
- [ ] A year of my own reading on the map
- [ ] One gap of my own, written down, and whether I want to fill it
