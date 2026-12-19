# wikidata-pylisting
Scripts per a recuperar dades de Wikidata i combinar-les amb altres API


# A la Viquipèdia

* [Seguiment de biografies](https://ca.wikipedia.org/wiki/Usuari:Toniher/Bios)
  * [Seguiment de biografies de dones](https://ca.wikipedia.org/wiki/Viquiprojecte:Viquidones/Progr%C3%A9s)
* [Evolució de biografies de dones](https://ca.wikipedia.org/wiki/Viquiprojecte:Viquidones/Evoluci%C3%B3)
* [Comprovacions de gènere](https://ca.wikipedia.org/wiki/Usuari:Toniher/StatsGender)
* [Problemàtiques de Wikidata i biografies](https://ca.wikipedia.org/wiki/Usuari:Toniher/CheckBios)
* [Tauler d'autoritats](https://ca.wikipedia.org/wiki/Usuari:Toniher/Autoritats)
* [Tauler d'autoritats (específic de dones)](https://ca.wikipedia.org/wiki/Viquiprojecte:Viquidones/Autoritats)

# Instal·lació i ús

## uv
Requires Python 3.14 and the MariaDB/MySQL client headers (`libmariadb-dev` or `libmysqlclient-dev`) to build `mysqlclient`.
Install [uv](https://docs.astral.sh/uv/) and sync the environment (dependencies in `pyproject.toml`):

    uv sync
    uv run python llistaBios.py --config ../allbios.json

## Pre-commit
Hooks (ruff, uv-lock, basic checks) run with [prek](https://github.com/j178/prek):

    uv run prek install
    uv run prek run --all-files
## Llistat d'últimes entrades de dones

SPARQL

    SELECT ?item ?itemLabel ?article WHERE {
      ?item wdt:P31 wd:Q5.
      ?item wdt:P21 wd:Q6581072 .
      ?article schema:about ?item .
      ?article schema:isPartOf <https://ca.wikipedia.org/> .
      SERVICE wikibase:label { bd:serviceParam wikibase:language "[AUTO_LANGUAGE],ca" } .
    } ORDER BY ?itemLabel

A continuació resultats per darrera creació. Màx. 50 títols per consulta

https://ca.wikipedia.org/w/api.php?action=query&prop=revisions&rvlimit=1&rvprop=timestamp&rvdir=newer&titles=A._Brun

Query:

    curl -X GET https://query.wikidata.org/sparql?query=(SPARQL) -H "Accept: text/tab-separated-values"

## Autoritats

* Dumps de Wikidata a: https://dumps.wikimedia.org/wikidatawiki/entities/

      python autoritiesCheck.py -config /home/toniher/remote-work/mediawiki/allbios.json -authorities conf/autoritats.tsv -dump /scratch/wikidata/20200727/wikidata-20200727-all.json.gz

## WhatLinks

Recupera pàgines amb plantilla autoritat:

      python whatLinksHere.py -config ../allbios.json -title  Plantilla:Autoritat


## Addició de plantilla Autoritat

      python afegeixAutoritat.py -config ../allbios.json -file llistatpagines.txt

# Consultes

* Vegeu ./queries

# Referències

* Presentació a Wiki Workshop 2021 https://slides.com/similis/wikiworkshop-2021-cawiki/
* Article en PDF https://wikiworkshop.org/2021/papers/Wiki_Workshop_2021_paper_9.pdf


<blockquote>
Hermoso Pulido, T. Simple Wikidata Analysis for Tracking and Improving Biographies in Catalan Wikipedia. in Companion Proceedings of the Web Conference 2021 582–583 (Association for Computing Machinery, 2021). doi:10.1145/3442442.3452344.
</blockquote>
