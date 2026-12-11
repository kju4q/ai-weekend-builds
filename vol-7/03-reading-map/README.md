# 03: Reading Map

**Status: plan and prompts.** There is no application code in this folder yet.
What is here is the spec, the prompts, and invented sample data, so you can
build it yourself with an assistant using the [build guide](../BUILD-GUIDE.md).
Nothing on this page is a result I measured on a build, because I have not
built it. I did check the sample data: a short script with a local embedding
model (`nomic-embed-text`) gets the numbers the acceptance checks ask for, and
they are quoted where they come up.

Every newsletter, paper alert and essay in your inbox, pulled into one local
store, turned into numbers by an embedding model, grouped, and drawn as a map
where related ideas sit together. The map also shows what is not there: two
subjects you read a lot about, and nothing in between.

| Difficulty | Time | Suggested stack |
|---|---|---|
| Medium | 4-6h | Python, SQLite, Ollama with `nomic-embed-text`, numpy |

## What you will build

- `ingest.py`: reads an inbox export (mbox, which is what most mail services
  give you), keeps the senders you listed as reading, strips footers, stores
  each item once
- `embed.py`: one vector of 768 numbers per item, stored in the same SQLite
  file
- `cluster.py`: k-means over the vectors, each cluster named by its most
  typical words
- `map.py`: a 2D map in one offline HTML file, one dot per item, colored by
  cluster, title on hover
- `gaps.py`: the items that sit between two clusters, and the pairs of
  clusters with nothing between them

## What you will learn

- **Embeddings**: a piece of text becomes a list of numbers, and texts that mean
  similar things get lists that point in similar directions. "Close in
  meaning" becomes a number you can compute
- **Cosine similarity**: the one formula behind search, recommendations and
  retrieval
- **Clustering and projection**: k-means finds the groups. PCA squashes 768
  dimensions to 2 so you can see them, and loses information doing it
- **Reading absence**: a gap is not something a search can find. It only shows
  up when everything is on one map

## Prerequisites

- Python 3.10+, `pip install numpy`
- [Ollama](https://ollama.com) and `ollama pull nomic-embed-text` (about 270 MB)
- An mbox export of your inbox, or of one label or folder in it
- No API key

## Local vs API

| Part | Runs where |
|---|---|
| Your inbox export | A local file you downloaded |
| Parsing and cleaning | 100% local |
| Embeddings | 100% local, Ollama |
| Clustering, map, gaps | 100% local, numpy |
| Optional: naming clusters in plain words | A model of your choice, only the titles |

## How it will work

```
inbox.mbox ──> ingest.py: keep senders in sources.json, decode, strip footers
                  │
                  v
             reading.db   items(id, title, source, date, body, embedding)
                  │
     embed.py: "search_document: " + title + body ──> 768 numbers
                  │
     cluster.py: k-means, cosine, k=5, best of 10 starts
                  │
        ┌─────────┴──────────┐
        v                    v
   map.py: PCA to 2D     gaps.py: for each item, how close it is to its
   map.html              nearest cluster vs its second nearest.
                         Small margin: an item between two subjects.
                         A pair with no such item: a gap.
```

## Build it in steps

The full spec with acceptance checks is in [SPEC.md](SPEC.md). In order:

1. **Ingest the sample inbox.** `sample-data/inbox.mbox` holds 45 messages: 40
   reading items from five invented sources and 5 that are not reading (a
   receipt, a parcel, a password reset, a friend, a calendar invite).
2. **Clean.** Every reading item is quoted-printable encoded and ends in an
   unsubscribe footer. Neither belongs in an embedding.
3. **Embed, and check the neighbors.** The answer key says which topic each
   item was written about. Each item's nearest neighbor should share it.
4. **Cluster.** Five topics went in. Five clusters should come out.
5. **Draw the map.** One offline HTML file.
6. **Find the bridges and the gaps.** Five items were written about two topics
   on purpose. One pair of topics was left with nothing between them.

## The sample data

Five invented sources, each about one topic, 7 items each, plus 5 bridge items
written about two topics:

| Source | Kind | Topic |
|---|---|---|
| The Night Shift Letter | newsletter | sleep |
| Small Weights | newsletter | running models on your own computer |
| Journal of Street Design | paper alerts | cycling and streets |
| Crock and Kettle | essays | fermenting food at home |
| The Ledger Weekly | newsletter | money and budgeting |

The bodies are 178 to 220 words. Most were drafted by a local model from the
titles and then edited: I removed real names, fixed contradictions, and wrote
five of them myself. The 45 sample emails are invented, drafted with a local
model and edited by hand, so the clusters are a test of the pipeline, not of
real reading.
`answer-key.json` has each item's topics, the 5 bridges, and the planted gap:
fermentation and local models.

My check script found four gap pairs, not one. The planted one, two that are
far apart anyway (cycling with fermentation, cycling with local models), and
local models with sleep. That last one has a planted bridge, "A sleep tracker
that never phones home", but the model reads it as a sleep piece with a privacy
paragraph, and its margin is not small. Which is a fair reading of the text. The
acceptance checks only ask about pairs whose answer did not depend on that.

## Verify checklist

- [ ] Ingest twice: 40 items, not 80, and the 5 non-reading emails skipped
- [ ] No footer text and no quoted-printable leftovers (`=20`, `=\n`) in any body
- [ ] At least 32 of the 35 single-topic items have a nearest neighbor from the
      same topic (my check: 35)
- [ ] Clusters match the answer key for at least 30 of 35 (my check: 35)
- [ ] `map.html` shows 40 dots and opens with wifi off
- [ ] At least 3 of the 5 planted bridges are among the 8 most in-between items
      (my check: 4)
- [ ] fermentation and local models are listed as a gap. cycling and sleep are
      not

## Extend it

- Your real inbox, one year of it, and look at your own gaps
- Search: embed a question, return the 5 nearest items. Same vectors, no new
  model
- The map over time: color by month and watch your reading drift
- Name each cluster in plain words with a small model, sending only titles
- Add saved web pages and highlights into the same store

## Common pitfalls

- **Embedding the footer.** Every newsletter from one sender ends the same way,
  so without cleaning they cluster by footer, not by subject.
- **Quoted-printable.** Mail bodies are encoded. `=20` and lines ending in `=`
  mean you read the raw payload instead of decoding it.
- **Forgetting the prefix.** `nomic-embed-text` expects `search_document: `
  before a document and `search_query: ` before a question. Without them the
  numbers are worse, and nothing errors.
- **Reading distances off the 2D map.** PCA keeps the biggest differences and
  drops the rest. Two dots that look close may not be. Compute gaps on the full
  vectors, then draw them.
- **Choosing k to make the picture pretty.** Pick it from the data (try 3 to 8
  and look at the inertia), and write down why.

## Files

- [SPEC.md](SPEC.md): paste-ready spec with milestones and acceptance checks
- [prompts.md](prompts.md): the prompts for your coding assistant
- `sample-data/inbox.mbox`: 45 invented emails, 40 of them reading
- `sample-data/sources.json`: the five senders that count as reading
- `sample-data/answer-key.json`: topics per item, the bridges, the planted gap

## Made by

[@qendresahhoti](https://instagram.com/qendresahhoti) on Instagram, [@qbuilder](https://tiktok.com/@qbuilder) on TikTok.
