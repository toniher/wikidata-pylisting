#!/usr/bin/env python
"""Print the date (YYYYMMDD) of the newest *complete* Wikidata JSON dump.

Dump directories under entities/ are created days before the -all.json.gz is
finished, so the newest directory often has no usable file yet. A dump counts as
complete only when the file is listed in its directory AND its checksum is in the
dump's md5sums file (written once the file is done). Prints nothing if none found.
"""

import re

import requests

URL = "https://dumps.wikimedia.org/wikidatawiki/entities/"

session = requests.Session()
session.headers["User-Agent"] = (
    "wikidata-pylisting (https://github.com/WikimediaCAT/wikidata-pylisting)"
)


def get(url):
    r = session.get(url, timeout=60)
    return r.text if r.ok else ""


dates = sorted(set(re.findall(r'href="(\d{8})/"', get(URL))), reverse=True)

for date in dates:
    name = f"wikidata-{date}-all.json.gz"
    if f'href="{name}"' not in get(f"{URL}{date}/"):
        continue
    md5s = get(f"{URL}{date}/wikidata-{date}-md5sums.txt")
    if re.search(rf"^[0-9a-f]{{32}}\s+{re.escape(name)}$", md5s, re.M):
        print(date)
        break
