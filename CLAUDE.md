# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Standalone Python scripts that pull biography data from Wikidata (SPARQL endpoint, entity JSON, full JSON dumps) and the Catalan Wikipedia API, store it in MySQL, and publish wikitext tables/stats back to ca.wikipedia.org pages (e.g. `User:Toniher/Bios`, `Viquiprojecte:Viquidones/*`). Comments, page names and some identifiers are in Catalan (`dones` = women, `genere` = gender, `autoritats` = authority control).

No package structure or tests — each `.py` is a top-level script that runs on import. Lint/format: ruff via prek (`.pre-commit-config.yaml`; `uv run prek run --all-files`).

## Setup

Python 3.14, managed with uv: `uv sync` (deps in `pyproject.toml`, locked in `uv.lock`; `mysqlclient` needs MariaDB/MySQL client headers). Run scripts with `uv run python <script>`. pandas 3: string columns keep NaN (not `"nan"`) and rows from `iterrows()` must not be assigned into — use local variables.

## Running

All scripts take a JSON config file (kept outside the repo, e.g. `../allbios.json`):

```json
{ "mw": {"host", "user", "password", "protocol"},
  "mysql": {"host", "user", "password", "database"},
  "targetpage", "milestonepage", "checkpage", "autpage", "evopagew", "logdir" }
```

Flags: every script takes `-c/--config`; others are `-l/--lang`, `-r/--reuse` (llistaBios), `-d/--dump`, `-a/--authorities` (autoritiesCheck), `-s/--specific` (autStats), `-t/--title` (whatLinksHere), `-f/--file` (afegeixAutoritat). Short = one letter + `-`, long = `--`.

```
uv run python llistaBios.py --config ../allbios.json [--lang ca] [--reuse]
uv run python autoritiesCheck.py --config ../allbios.json --authorities conf/autoritats.tsv --dump /path/wikidata-YYYYMMDD-all.json.gz
uv run python autStats.py --config ../allbios.json [--specific dones]
uv run python evoStats.py --config ../allbios.json
uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Autoritat
uv run python afegeixAutoritat.py --config ../allbios.json --file llistatpagines.txt
./downloadDump.sh   # weekly cron: newest *complete* dump (getDateLastDump.py checks md5sums) -> download+md5 into $DOWN -> autoritiesCheck -> autStats (all + dones); skips already-processed dates ($DOWN/last_processed), flock-guarded
```

**Side effects:** running scripts edits live Wikipedia pages (`page.save(..., bot=True)`) when MW credentials are configured, and drops/recreates MySQL tables. Don't run them casually.

## Data flow / shared MySQL schema

Scripts communicate only via MySQL tables:

- `llistaBios.py` — article→QID from cawiki `pageprops`, then P31=Q5/P21 checked on WDQS in 5000-QID `VALUES` batches (a single SPARQL query times out and WDQS returns a silently truncated 200 — never go back to it; aborts if list < 90% of stored) → finds articles missing from `bios`, fetches creation date/user via MW API (one call per article, no sleep, flushed to DB every 500 so runs resume; first run ~14 h) (cached to `/tmp/allbios.missing.csv`; `--reuse` skips the API step and reloads it) → upserts `bios` (article, cdate, cuser), rebuilds `wikidata` (id↔article) and `gender` (id↔gender QID), deletes `bios` rows no longer in `wikidata`. Publishes bios lists, women list (`Q6581072`), check pages (moved/missing/unknown/multiple gender) and gender counts.
- `autoritiesCheck.py` — streams the gzipped Wikidata JSON dump line by line, regex-matches item IDs and property IDs listed in `conf/autoritats.tsv` (cols: name, description, P-prop, authtype), rebuilds `authorities` (id, authority prop) and `authtypes`.
- `whatLinksHere.py` — fills `whatlinks` with pages transcluding a template (e.g. `Plantilla:Autoritat`).
- `autStats.py` — joins `bios`, `wikidata`, `gender`, `whatlinks`, `authorities`, `authtypes` to publish the authority-control dashboard; `--specific dones` restricts to women and targets the Viquidones page.
- `evoStats.py` — monthly evolution of women biographies from `bios` → `Viquiprojecte:Viquidones/Evolució`. Charts are yearly (weekly for the last year); the monthly detail is in the table.
- `afegeixAutoritat.py` — adds `{{Autoritat}}` template to the pages listed in a file.
- Every run inserts a row into `run` (`name` = `bios`/`auth`), used for dating outputs.

Helper functions (`printToWiki`, `formatWikidata`, `formatCawiki`, config/connection boilerplate) are copy-pasted across scripts rather than shared; change each copy when modifying them.

Charts: the Graph extension (`{{Graph:Chart}}`) is disabled on Wikimedia. Scripts use inline `{{#invoke:Chart|...}}` (cawiki `Mòdul:Chart`, bar/pie only). The Chart extension (`{{#chart:...}}`) was discarded on purpose: its data must live in Commons.

`queries/*.sql` are ad-hoc analysis queries against the same schema. `conf/autoritats.tsv` source: https://ca.wikipedia.org/wiki/M%C3%B2dul:Authority_control
