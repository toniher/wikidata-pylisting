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
Cal Python 3.14 i les capçaleres del client MariaDB/MySQL (`libmariadb-dev` o `libmysqlclient-dev`) per a compilar `mysqlclient`.
Instal·leu [uv](https://docs.astral.sh/uv/) i sincronitzeu l'entorn (dependències a `pyproject.toml`):

    uv sync
    uv run python llistaBios.py --config ../allbios.json

## Pre-commit
Els hooks (ruff, uv-lock, comprovacions bàsiques) s'executen amb [prek](https://github.com/j178/prek):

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

Consulta:

    curl -X GET https://query.wikidata.org/sparql?query=(SPARQL) -H "Accept: text/tab-separated-values"

## Autoritats

* Dumps de Wikidata a: https://dumps.wikimedia.org/wikidatawiki/entities/

      uv run python autoritiesCheck.py --config ../allbios.json --authorities conf/autoritats.tsv --dump /data/wikidata/wikidata-20261214-all.json.gz

Normalment no s'executa a mà: `downloadDump.sh` descarrega el dump i l'executa, com a tasca cron setmanal (vegeu [Desplegament](#desplegament)).

## WhatLinks

Recupera les pàgines que inclouen una plantilla. Cal una execució per a cadascuna de les tres que fa servir `autStats.py`; si en falta alguna, el seu recompte surt a 0:

      uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Autoritat
      uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Falta_verificar_admissibilitat
      uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Falten_referències

Escriviu els noms amb `_` i no amb espais: `autStats.py` busca exactament aquest text.



## Addició de plantilla Autoritat

      python afegeixAutoritat.py --config ../allbios.json --file llistatpagines.txt

# Desplegament

Els taulers d'autoritats depenen del dump JSON complet de Wikidata (~150 GB comprimit amb gzip), que Wikimedia publica aproximadament un cop per setmana. `downloadDump.sh` està pensat per a executar-se **com a tasca cron setmanal**.

## Com funciona `downloadDump.sh`

Els dumps no estan llestos tan bon punt n'apareix el directori. El directori `entities/AAAAMMDD/` (amb el nom del dia en què *comença* el dump, normalment un dilluns) es crea uns dies abans que `wikidata-AAAAMMDD-all.json.gz` estigui acabat, i alguns directoris només arriben a contenir dumps de lexemes o *truthy*. Un script que sempre agafi el directori més recent falla quan el cron s'executa en mal moment.

Per això l'script:

1. `getDateLastDump.py` recorre els directoris del més recent al més antic i retorna el primer on `wikidata-AAAAMMDD-all.json.gz` apareix al llistat **i** la seva suma de verificació és a `wikidata-AAAAMMDD-md5sums.txt`, que només s'escriu quan el fitxer és complet. Si el dump més recent encara s'està generant, s'utilitza l'anterior complet.
2. Surt sense fer res si la data d'aquest dump no és posterior a la de l'últim processat (desada a `$DOWN/last_processed`). Així, la tasca es pot executar més sovint que setmanalment sense descarregar dues vegades.
3. Comprova que existeix el fitxer de configuració (`CONFJSON`) abans de començar, perquè un camí erroni no es descobreixi després d'hores de descàrrega.
4. Agafa un bloqueig (`flock`), de manera que una nova execució surt si l'anterior encara està descarregant o processant.
5. Esborra els dumps antics de `$DOWN` i descarrega amb `wget -c`. Una descàrrega interrompuda es reprèn, i una de fallida es reintenta (`RETRIES`, 3 per defecte, cada 10 min). El fitxer es comprova amb `md5sum`; si no coincideix, s'esborra i es torna a descarregar.
6. Executa `autoritiesCheck.py`, `autStats.py` i `autStats.py --specific dones`, i després desa la data a `last_processed`.

Codis de sortida: `0` = fet, o res a fer / ja s'està executant; `1` = no es troba el fitxer de configuració, no s'ha trobat cap dump complet, ha fallat la descàrrega o la suma de verificació, o ha fallat algun pas del processament. En els casos d'error no s'actualitza `last_processed`, de manera que la següent execució ho torna a provar.

Configuració, mitjançant variables d'entorn:

* `DOWN` (per defecte `/data/wikidata`): directori de descàrrega. Hi ha un sol dump i els fitxers de bloqueig i d'estat.
* `CONFJSON` (per defecte `../allbios.json`): fitxer de configuració, amb camí absolut o relatiu al directori del repositori. Si és en un altre lloc: `CONFJSON=/camí/a/allbios.json ./downloadDump.sh` (o `CONFJSON=...` al crontab).
* `RETRIES` (per defecte `3`): intents de descàrrega.

## Pas a pas

1. **Paquets del sistema** (Debian/Ubuntu):

       sudo apt install git curl wget coreutils util-linux build-essential pkg-config libmariadb-dev mariadb-server

   Instal·leu [uv](https://docs.astral.sh/uv/) amb l'usuari que executarà la tasca (s'instal·la a `~/.local/bin`):

       curl -LsSf https://astral.sh/uv/install.sh | sh

   El projecte obliga uv a fer servir el seu propi Python (`python-preference = "only-managed"` a `pyproject.toml`), que ja inclou les capçaleres (`Python.h`) necessàries per a compilar `mysqlclient`. Un Python del sistema no les sol tenir si no s'instal·la `python3.14-dev`. Si en sincronitzar apareix l'error *«you need to install a library that provides `Python.h`»*, l'entorn `.venv` es va crear amb el Python del sistema: esborreu-lo i torneu a sincronitzar:

       rm -rf .venv && uv sync

2. **Disc**: `$DOWN` necessita espai per a un dump més marge, uns **250 GB** lliures (el dump creix amb el temps). L'usuari del cron n'ha de ser el propietari:

       sudo mkdir -p /data/wikidata && sudo chown "$USER" /data/wikidata

3. **Base de dades**: creeu la base de dades i un usuari (els scripts creen les seves pròpies taules):

       sudo mariadb -e "CREATE DATABASE allbios CHARACTER SET utf8mb4;
         CREATE USER 'allbios'@'localhost' IDENTIFIED BY 'CANVIEU-HO';
         GRANT ALL ON allbios.* TO 'allbios'@'localhost';"

4. **Codi**:

       git clone https://github.com/WikimediaCAT/wikidata-pylisting.git
       cd wikidata-pylisting
       uv sync

5. **Configuració**: creeu `../allbios.json` (fora del repositori, al costat) i feu-hi `chmod 600`, ja que conté contrasenyes:

       { "mw": {"host": "ca.wikipedia.org", "user": "UsuariBot@nombot", "password": "...", "protocol": "https"},
         "mysql": {"host": "localhost", "user": "allbios", "password": "CANVIEU-HO", "database": "allbios"},
         "targetpage": "...", "milestonepage": "...", "checkpage": "...", "autpage": "...",
         "evopagew": "...", "logdir": "..." }

   Feu servir una [contrasenya de bot](https://ca.wikipedia.org/wiki/Especial:BotPasswords) per a `mw`. Els scripts desen canvis a pàgines reals de la Viquipèdia.

6. **Primera càrrega**, en aquest ordre, perquè `autStats.py` combina taules que omplen altres scripts:

       uv run python -u llistaBios.py --config ../allbios.json                            # bios, wikidata, gender
       uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Autoritat  # whatlinks
       uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Falta_verificar_admissibilitat
       uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Falten_referències
       ./downloadDump.sh                                                                  # authorities, authtypes + taulers

   Les primeres execucions són llargues. Feu-les dins de `tmux`/`screen` o amb `nohup`:
   * `llistaBios.py`: ~15 h la primera vegada (vegeu [Rendiment de `llistaBios.py`](#rendiment-de-llistabiospy)). Si s'interromp, torneu-lo a executar (sense `--reuse`) i continua on s'havia quedat.
   * `downloadDump.sh`: moltes hores (la descàrrega i després el recorregut de tot el dump).

7. **Cron**: executeu `crontab -e` amb el mateix usuari i afegiu-hi alguna cosa semblant a:

       PATH=/home/USUARI/.local/bin:/usr/local/bin:/usr/bin:/bin
       MAILTO=vos@example.org
       REPO=/camí/a/wikidata-pylisting
       # CONFJSON=/camí/a/allbios.json   # si no és a $REPO/../allbios.json

       # Dump de Wikidata + autoritats: setmanal, dijous a les 02:00
       0 2 * * 4  $REPO/downloadDump.sh >> /var/log/wikidata-pylisting/dump.log 2>&1
       # Llistes de biografies: diari
       0 3 * * *  cd $REPO && flock -n /tmp/llistaBios.lock uv run python -u llistaBios.py --config ../allbios.json >> /var/log/wikidata-pylisting/bios.log 2>&1
       # Ús de les plantilles, que fan servir els taulers: setmanal, dimecres
       30 5 * * 3 cd $REPO && uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Autoritat >> /var/log/wikidata-pylisting/whatlinks.log 2>&1
       40 5 * * 3 cd $REPO && uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Falta_verificar_admissibilitat >> /var/log/wikidata-pylisting/whatlinks.log 2>&1
       50 5 * * 3 cd $REPO && uv run python whatLinksHere.py --config ../allbios.json --title Plantilla:Falten_referències >> /var/log/wikidata-pylisting/whatlinks.log 2>&1
       # Evolució de biografies de dones: mensual
       0 6 1 * *  cd $REPO && uv run python evoStats.py --config ../allbios.json >> /var/log/wikidata-pylisting/evo.log 2>&1

   Notes:
   * `flock -n` evita que una execució de `llistaBios.py` comenci mentre l'anterior encara s'executa (per exemple, si la primera càrrega encara no ha acabat). `downloadDump.sh` ja porta el seu propi bloqueig.
   * El cron té un `PATH` mínim, de manera que la línia `PATH` ha d'incloure el directori on hi ha `uv`.
   * Creeu primer el directori de registres: `sudo mkdir -p /var/log/wikidata-pylisting && sudo chown "$USER" /var/log/wikidata-pylisting`. Valoreu afegir-hi una regla de `logrotate`.
   * El dijous és una proposta: el dump JSON d'una execució amb data de dilluns sol estar complet dimarts o dimecres. Com que l'script omet els dumps ja processats, una programació diària (`0 2 * * *`) també és segura i agafa cada dump tan bon punt és complet.
   * Si `MAILTO` està definit i la màquina pot enviar correu, el cron envia per correu qualsevol sortida no redirigida. Els errors apareixen al registre com a línies amb data i hora.

## Rendiment de `llistaBios.py`

* **Llista de biografies**: una sola consulta SPARQL de tots els humans amb article a la Viquipèdia supera el límit de 60 s del WDQS. El WDQS respon igualment amb HTTP 200 però amb el resultat **tallat**, i les biografies que faltaven s'esborraven de `bios`. Ara l'script:
  1. obté la correspondència article → element de Wikidata de l'API de la Viquipèdia (`pageprops`, ~10 min);
  2. comprova P31 = Q5 i P21 al WDQS en lots de 5.000 elements (~15 min, cada consulta molt per sota del límit);
  3. si una consulta falla de manera repetida, s'atura abans de tocar la base de dades. També s'atura si la llista nova té menys del 90 % de les biografies desades.
* **Dates i usuaris de creació**: l'API només dona la primera revisió d'una pàgina en consultes d'una sola pàgina, de manera que cal una petició per article (~0,25 s). Per a ~210.000 articles, la primera càrrega triga **~14 h**. Abans hi havia una pausa d'1 s per petició, que la feia durar ~3 dies. Les execucions següents només consulten els articles nous.
  * Els resultats es desen a la base de dades cada 500 articles. Una execució interrompuda es reprèn on s'havia quedat, i la connexió MySQL no queda inactiva prou temps per a tancar-se per `wait_timeout`.
  * Les peticions són en sèrie, tal com demana la [política d'ús de l'API](https://www.mediawiki.org/wiki/API:Etiquette), amb un User-Agent descriptiu, i `mwclient` espera automàticament quan els servidors van carregats (`maxlag`).
* **Base de dades**: les comprovacions per article fan servir l'índex (abans, `BINARY article` recorria tota la taula per a cada fila). Les taules `wikidata` i `gender` s'omplen amb insercions de múltiples files, i la neteja de `bios` és un únic `DELETE ... JOIN`.

## Operacions

* Seguir `llistaBios.py` (sobretot la primera càrrega). Amb `-u` la sortida no queda retinguda en memòria intermèdia quan es redirigeix a un fitxer:

      tail -f /var/log/wikidata-pylisting/bios.log | grep -E "articles|WDQS|Saved|failed|aborting"

  Fases: `N articles with a Wikidata item` (API de la Viquipèdia) → `WDQS: x/y items` (lots de Wikidata) → `N articles to query` (total de dates de creació a demanar) → `Saved N so far` cada 500 articles (~2 min). Temps restant ≈ (total − desats) × 0,25 s. També es pot veure el progrés a la base de dades, que creix de 500 en 500: `SELECT COUNT(*) FROM bios;`
* Comprovar l'estat: `tail /var/log/wikidata-pylisting/dump.log` i `cat /data/wikidata/last_processed`.
* Forçar que es torni a processar el dump actual: `rm /data/wikidata/last_processed && ./downloadDump.sh`.
* Reprendre després d'una fallada del processament (p. ex. configuració no trobada): torneu a executar `./downloadDump.sh`; no torna a descarregar el dump, només en repeteix la comprovació `md5sum`.
* Veure quin dump s'utilitzaria: `uv run python getDateLastDump.py`.

# Consultes

* Vegeu ./queries

# Referències

* Presentació a Wiki Workshop 2021 https://slides.com/similis/wikiworkshop-2021-cawiki/
* Article en PDF https://wikiworkshop.org/2021/papers/Wiki_Workshop_2021_paper_9.pdf


<blockquote>
Hermoso Pulido, T. Simple Wikidata Analysis for Tracking and Improving Biographies in Catalan Wikipedia. in Companion Proceedings of the Web Conference 2021 582–583 (Association for Computing Machinery, 2021). doi:10.1145/3442442.3452344.
</blockquote>
