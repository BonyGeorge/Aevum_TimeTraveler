# Passage corpus (starter)

Hand-picked excerpts from the source books in `sources/`, formatted for the app's RAG layer.
`utils/rag.py` loads these passages, retrieves era/persona-relevant candidates, and the UI shows
citations only for validated source IDs returned by the model.

## What's here

| File | Era | Passages | Status |
|---|---|---|---|
| `ancient-egypt.md` | Ancient Egypt | 7 | done (Volume 1) |
| `medieval-europe.md` | Medieval Europe | 9 | done (Volume 1) |
| `victorian-london.md` | Victorian London | 13 | done (Volume 2) |

## Source and license

- *World History, Volume 1: to 1500* — Kordas, Lynch, Nelson, Tatlock — OpenStax, Rice University
- https://openstax.org/details/books/world-history-volume-1
- *World History, Volume 2: from 1400* — same authors, OpenStax, Rice University
- https://openstax.org/details/books/world-history-volume-2
- **CC BY-NC-SA 4.0** — attribution required, **non-commercial**, share-alike.

Note: this is *not* plain CC BY 4.0. It's fine for a course project, but a commercial release
would need different sources or permission. Every passage keeps author, title, section, page, and
license so a citation can be shown in the UI.

## Passage format

One block per passage:

```text
## <id>
- Era: <era id>
- Personas: <persona ids this helps>
- Topic: <short label>
- Page: <printed page in the book>
- Why: <one line on how a character would use it>
> <verbatim excerpt>
```

Excerpts are verbatim, 100–250 words, one topic each. `[…]` marks text skipped inside a quote.

## What the book is good and bad at

Good: era-level world facts — the Nile and its flood, temple stores and scribes, trade goods;
feudal and manorial society, rural labour, famine, plague, post-plague labour; gas and electric
lighting, the telegraph as a global system, clerical work and schooling, print culture and
leisure, department stores, housing, street filth, the Underground, coal smoke and health, pubs
as social infrastructure, imperial provenance of museum objects.

Bad: the trades of specific characters. There is no passage on baking or ovens (Tia), no boat
construction detail (Kha), no village herbal practice (Alice), no craft apprenticeship (Thomas),
and only fragments on storytelling (Joan). For Victorian London there is nothing on a telegraph
office (Ada), museum guiding (Arthur), or botanical illustration (Eleanor), and the Great
Exhibition of 1851 does not appear at all. The textbook is political and social history, not
material culture.

## Gaps to fill

- **Tia (baker):** Egyptian bread, ovens, grain, market — Met Heilbrunn essays, museum pages.
- **Kha (boat builder):** Nile boats, timber, Khufu ship — museum pages.
- **Alice (healer):** medieval herbal/medical recipes — public-domain herbals.
- **Thomas (apprentice):** guild ordinances, workshop practice.
- **Joan (storyteller):** medieval tales, fabliaux, saints' lives.
- **Ada (telegraph clerk):** period telegraph history or Post Office accounts.
- **Arthur (museum guide):** Victorian museum guidebooks and catalogues; the 1851 Great Exhibition.
- **Eleanor (botanical illustrator):** Curtis's *Botanical Magazine*, Jane Loudon, drawing manuals.

## If this becomes retrieval

- Chunk size here is already right (one passage = one chunk); no need to re-chunk.
- Tag by `era` and `personas` so retrieval can filter before similarity search.
- Passages describe the *world*; the persona prompt still decides what the character would know.
- Keep citations in the UI, not in the character's voice.
