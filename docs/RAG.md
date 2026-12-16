# RAG behavior (Aevum)

## Configuration (`utils/rag.py`)
- `RAG_ENABLED` (default `True`): enable/disable retrieval.
- `RAG_TOP_K` (default `3`): max passages considered per turn.
- `RAG_MIN_SCORE` (default `2`): minimum keyword-overlap score; below this no passage is used/cited.
- `RAG_MAX_PASSAGE_CHARS` (default `900`): max excerpt chars injected per reference note.

## Retrieval
- Corpus: Markdown passages in `sources/passages/*.md` (excluding `README.md`).
- Hard filter: era must match.
- Persona preference: persona-tagged passages preferred; era-only fallback allowed.
- Scoring: simple keyword overlap over topic/text after stopword + generic-era-token filtering.
- No-hit/low-support: returns no passages.

## Prompt grounding
- Retrieved passages are injected as reference notes (ID + source metadata + excerpt).
- Notes are background only: character never mentions sources/notes/URLs/page numbers.
- Model must not copy note wording; use notes only when supported.
- Precise dates/names only when asked.

## Citations
- Model returns structured output: `reply` + `source_ids` (or `source_ids_used`).
- Only candidate IDs from the current turn are accepted.
- Citations are resolved from stored passage metadata and shown in the UI under "Sources".
- Character voice never contains citations; UI shows citation panel only when cited IDs resolve.
- Malformed model output falls back to plain reply with no citations.

## Manual precision set (smoke)
Expected: cite/supporting passage or no citation (fail safe).
- Ancient Egypt / Merit: "How did scribes learn their craft?" -> cite `ancient-egypt-scribes-06` (or related scribe passage).
- Ancient Egypt / Merit: "What do you know about Cairo, Egypt?" -> no citation.
- Medieval Europe / Alice: "How did the feudal manor and serf labor work?" -> cite manor passage.
- Medieval Europe / Thomas: "What was apprenticeship like in a medieval town?" -> likely no citation (corpus gap).
- Victorian London / Ada: "How does the telegraph send messages?" -> cite telegraph passage.
- Victorian London / Arthur: "What was the Great Exhibition of 1851 like?" -> no citation (corpus gap).
