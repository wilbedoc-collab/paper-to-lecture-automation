# PLA Public Export

Public-facing repository for the Paper-to-Lecture Automation (PLA) project family.

## Included
- `thesis_foundry/` for thesis-to-lecture and preserve-first deepening work
- `router_orchestrator/` for routing and job decomposition logic
- `exploration_mapper/` for exploratory literature mapping
- `docs/` for selected architecture and master pipeline notes
- `tests_public/` for a small public-safe subset of runnable scripts

## Excluded on purpose
- personal assistant memory and session files
- local machine/runtime state
- private logs, screenshots, and broad tmp artifacts
- broad generated outputs not suitable for public distribution
- OpenClaw control-plane code outside this workspace export

## Intent
This repository is a cleaned public export intended for architecture review, code sharing, and gradual open documentation of the PLA system.

## Current status
This is a curated export, not a perfect productized release. More cleanup, documentation, and packaging are still needed.
