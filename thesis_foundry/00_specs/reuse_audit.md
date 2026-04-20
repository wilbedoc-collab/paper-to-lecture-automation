# Reuse Audit

## Existing ECM_longevity_MVP assets to inspect

### REUSE_WITH_ADAPTER candidates
- `run_mvp.py` — retrieval entry scaffold
- `rule_based_prescreen.py` — screening backbone that may be adapted for polarity mode
- `build_shortlist.py` — may be adapted into thesis-priority ranking
- `build_extraction_queue.py` — may be adapted for evidence table construction
- `refine_shortlist_cards.py` and batch refiners — may inform sentence-level support phrasing

### REUSE_AS_IS candidates
- existing directory/output conventions
- CSV / JSON / markdown export patterns
- PubMed metadata artifacts under `01_raw/`

### SPLIT_GENERIC_AND_THESIS_MODE candidates
- lecture generation logic
- claim card logic
- evidence summary logic

### RETAIN_AS_SECONDARY
- `05_lecture_forging/` broad lecture pipeline as editorial support layer

## Current status
Initial audit skeleton only. Detailed per-module mapping still pending.
