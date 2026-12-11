# Prompts: Reading Map

The prompts I would use with a coding assistant to build this from
[SPEC.md](SPEC.md). Each one ends by holding back the next step, for the reason
in the [build guide](../BUILD-GUIDE.md).

## Prompt 1: Plan it from the spec

```
I am building a local map of everything I read: newsletters, paper alerts and
essays from an mbox export, embedded with a local model, clustered, and drawn
in 2D with the gaps visible. Here is the spec:

{paste SPEC.md}

Give me a plan: the milestones in order, the files each one creates, and the
two places this is most likely to go wrong. Then explain, with no code, what
an embedding is and why I should compute gaps on the full vectors and not on
the 2D map. Do not write any code yet.
```

## Prompt 2: M1 and M2, ingest and clean

```
We are on M1 and M2: {paste M1 and M2}.

Here is sources.json and the raw text of one message from the sample mbox:

{paste sample-data/sources.json}
{paste one message from sample-data/inbox.mbox, headers included}

Write ingest.py with the standard library mailbox and email modules. Keep only
senders in sources.json, store the others in the skipped table, decode
quoted-printable properly, cut the footer from the underscore rule down, and
use Message-ID so a second run adds nothing. Do not write the next layer until
I confirm this one.
```

## Prompt 3: M3, embed and check the neighbors

```
We are on M3: {paste M3}.

Write embed.py: for every item without an embedding, send
"search_document: " + title + "\n\n" + body to nomic-embed-text through
Ollama's /api/embed on localhost, in batches, normalize each vector to length
1, and store it as a float32 blob. Then check.py neighbours: for each of the 35
single-topic items in answer-key.json, is its most similar other item from the
same topic? Print the count. Do not write the next layer until I confirm this
one.
```

## Prompt 4: M4 and M5, clusters and the map

```
We are on M4 and M5: {paste M4 and M5}.

Write cluster.py: k-means with cosine similarity, 10 random starts, keep the
lowest inertia, store the cluster per item, and name each cluster by the 5
words most typical of it compared with the rest. Then map.py: PCA to 2D with
numpy, one self-contained HTML file, an SVG dot per item with class "dot",
colored by cluster, title and source on hover. Tell me what PCA throws away
when it goes from 768 dimensions to 2. Do not write the next layer until I
confirm this one.
```

## Prompt 5: M6, bridges and gaps

```
We are on M6: {paste M6}.

Write gaps.py using the margin and gap definitions in the spec, on the full
vectors. gaps.md lists the 8 smallest-margin items with their two clusters,
then every gap pair. map.py draws a dashed line between the centers of each
gap pair. check.py bridges and check.py gaps compare with answer-key.json,
mapping each cluster to the topic most of its items have. Do not add anything
after this milestone.
```

## Tuning

- **It reaches for a vector database**: add "SQLite and numpy. 40 items, or
  4,000, fit in memory."
- **It uses t-SNE or UMAP first**: add "PCA first, so I can read every line.
  UMAP is an extension."
- **Clusters split by source, not subject**: the footers are still in the
  bodies. Go back to M2.
- **It forgets the `search_document: ` prefix**: add it to the spec's
  constraints, and re-embed. Nothing errors without it, the numbers are just
  worse.

## A note on privacy

Your inbox is the most personal export you own. Every prompt here uses the
sample mbox. When you run it on your own, nothing leaves the machine, and
`reading.db` stays out of git.
