#!/bin/bash
# Download the newest complete Wikidata JSON dump, verify it and refresh the
# authorities tables and dashboards. Meant to run from cron (weekly).
# Safe to run often: skips if the newest complete dump was already processed,
# and exits if another run is still going.
#
# Overridable via environment: DOWN, CONFJSON, RETRIES
set -euo pipefail

SCRIPTDIR=$(cd "$(dirname "$0")" && pwd)
DOWN=${DOWN:-/data/wikidata}
CONFJSON=${CONFJSON:-../allbios.json} # relative to SCRIPTDIR, or absolute
RETRIES=${RETRIES:-3}
BASEURL=https://dumps.wikimedia.org/wikidatawiki/entities
STATE=$DOWN/last_processed

log() { echo "[$(date '+%F %T')] $*"; }

cd "$SCRIPTDIR"
if [[ ! -r $CONFJSON ]]; then
	log "Config $CONFJSON not found (set CONFJSON=/path/to/allbios.json)"
	exit 1
fi
CONFJSON=$(realpath "$CONFJSON")
mkdir -p "$DOWN"

# One run at a time (a download takes hours)
exec 9>"$DOWN/.downloadDump.lock"
if ! flock -n 9; then
	log "Another run is in progress, exiting"
	exit 0
fi

DATE=$(uv run python getDateLastDump.py)
if [[ -z $DATE ]]; then
	log "No complete dump found at $BASEURL"
	exit 1
fi

LAST=$(cat "$STATE" 2>/dev/null || true)
if [[ -n $LAST && ! $DATE > $LAST ]]; then
	log "Newest complete dump ($DATE) already processed, nothing to do"
	exit 0
fi

FILE=wikidata-$DATE-all.json.gz
log "Using dump $DATE"

cd "$DOWN"
curl -fsS "$BASEURL/$DATE/wikidata-$DATE-md5sums.txt" | grep -E "  $FILE\$" >"$FILE.md5"

# Remove older dumps (each is ~150 GB)
find . -maxdepth 1 \( -name 'wikidata-*-all.json.gz' -o -name 'wikidata-*-all.json.gz.md5' \) \
	! -name "$FILE" ! -name "$FILE.md5" -delete

ok=0
for ((i = 1; i <= RETRIES; i++)); do
	# -c resumes a partial download from a previous attempt or run
	if wget -c -q -t 10 --waitretry=60 "$BASEURL/$DATE/$FILE"; then
		if md5sum --strict -c "$FILE.md5"; then
			ok=1
			break
		fi
		log "Checksum mismatch, discarding file"
		rm -f "$FILE"
	else
		log "Download failed (attempt $i/$RETRIES)"
	fi
	if ((i < RETRIES)); then sleep 600; fi
done

if [[ $ok -ne 1 ]]; then
	log "Could not get a valid $FILE after $RETRIES attempts"
	exit 1
fi

cd "$SCRIPTDIR"
log "Processing authorities"
uv run python autoritiesCheck.py --config "$CONFJSON" --authorities conf/autoritats.tsv --dump "$DOWN/$FILE"
uv run python autStats.py --config "$CONFJSON"
uv run python autStats.py --config "$CONFJSON" --specific dones

echo "$DATE" >"$STATE"
log "Done ($DATE)"
