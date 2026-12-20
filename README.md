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

      uv run python autoritiesCheck.py -config ../allbios.json -authorities conf/autoritats.tsv -dump /data/wikidata/wikidata-20261214-all.json.gz

Normalment no s'executa a mà: `downloadDump.sh` descarrega el dump i l'executa, com a tasca cron setmanal (vegeu [Desplegament](#desplegament)).

## WhatLinks

Recupera pàgines amb plantilla autoritat:

      python whatLinksHere.py -config ../allbios.json -title  Plantilla:Autoritat


## Addició de plantilla Autoritat

      python afegeixAutoritat.py -config ../allbios.json -file llistatpagines.txt

# Desplegament

Els taulers d'autoritats depenen del dump JSON complet de Wikidata (~150 GB comprimit amb gzip), que Wikimedia publica aproximadament un cop per setmana. `downloadDump.sh` està pensat per a executar-se **com a tasca cron setmanal**.

## Com funciona `downloadDump.sh`

Els dumps no estan llestos tan bon punt n'apareix el directori. El directori `entities/AAAAMMDD/` (amb el nom del dia en què *comença* el dump, normalment un dilluns) es crea uns dies abans que `wikidata-AAAAMMDD-all.json.gz` estigui acabat, i alguns directoris només arriben a contenir dumps de lexemes o *truthy*. Un script que sempre agafi el directori més recent falla quan el cron s'executa en mal moment.

Per això l'script:

1. `getDateLastDump.py` recorre els directoris del més recent al més antic i retorna el primer on `wikidata-AAAAMMDD-all.json.gz` apareix al llistat **i** la seva suma de verificació és a `wikidata-AAAAMMDD-md5sums.txt`, que només s'escriu quan el fitxer és complet. Si el dump més recent encara s'està generant, s'utilitza l'anterior complet.
2. Surt sense fer res si la data d'aquest dump no és posterior a la de l'últim processat (desada a `$DOWN/last_processed`). Així, la tasca es pot executar més sovint que setmanalment sense descarregar dues vegades.
3. Agafa un bloqueig (`flock`), de manera que una nova execució surt si l'anterior encara està descarregant o processant.
4. Esborra els dumps antics de `$DOWN` i descarrega amb `wget -c`. Una descàrrega interrompuda es reprèn, i una de fallida es reintenta (`RETRIES`, 3 per defecte, cada 10 min). El fitxer es comprova amb `md5sum`; si no coincideix, s'esborra i es torna a descarregar.
5. Executa `autoritiesCheck.py`, `autStats.py` i `autStats.py -specific dones`, i després desa la data a `last_processed`.

Codis de sortida: `0` = fet, o res a fer / ja s'està executant; `1` = no s'ha trobat cap dump complet, ha fallat la descàrrega o la suma de verificació, o ha fallat algun pas del processament. En els casos d'error no s'actualitza `last_processed`, de manera que la següent execució ho torna a provar.

Configuració, mitjançant variables d'entorn:

* `DOWN` (per defecte `/data/wikidata`): directori de descàrrega. Hi ha un sol dump i els fitxers de bloqueig i d'estat.
* `CONFJSON` (per defecte `../allbios.json`): fitxer de configuració, amb camí absolut o relatiu al directori del repositori.
* `RETRIES` (per defecte `3`): intents de descàrrega.

## Pas a pas

1. **Paquets del sistema** (Debian/Ubuntu):

       sudo apt install git curl wget coreutils util-linux build-essential pkg-config libmariadb-dev mariadb-server

   Instal·leu [uv](https://docs.astral.sh/uv/) amb l'usuari que executarà la tasca (s'instal·la a `~/.local/bin`):

       curl -LsSf https://astral.sh/uv/install.sh | sh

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

       uv run python llistaBios.py --config ../allbios.json                               # bios, wikidata, gender
       uv run python whatLinksHere.py -config ../allbios.json -title Plantilla:Autoritat  # whatlinks
       ./downloadDump.sh                                                                  # authorities, authtypes + taulers

   La primera execució de `downloadDump.sh` triga moltes hores (la descàrrega i després el recorregut de tot el dump). Executeu-la dins de `tmux`/`screen` o amb `nohup`.

7. **Cron**: executeu `crontab -e` amb el mateix usuari i afegiu-hi alguna cosa semblant a:

       PATH=/home/USUARI/.local/bin:/usr/local/bin:/usr/bin:/bin
       MAILTO=vos@example.org
       REPO=/camí/a/wikidata-pylisting

       # Dump de Wikidata + autoritats: setmanal, dijous a les 02:00
       0 2 * * 4  $REPO/downloadDump.sh >> /var/log/wikidata-pylisting/dump.log 2>&1
       # Llistes de biografies i ús de la plantilla, que fan servir els taulers: setmanal, dimecres
       0 3 * * 3  cd $REPO && uv run python llistaBios.py --config ../allbios.json >> /var/log/wikidata-pylisting/bios.log 2>&1
       30 5 * * 3 cd $REPO && uv run python whatLinksHere.py -config ../allbios.json -title Plantilla:Autoritat >> /var/log/wikidata-pylisting/whatlinks.log 2>&1
       # Evolució de biografies de dones: mensual
       0 6 1 * *  cd $REPO && uv run python evoStats.py -config ../allbios.json >> /var/log/wikidata-pylisting/evo.log 2>&1

   Notes:
   * El cron té un `PATH` mínim, de manera que la línia `PATH` ha d'incloure el directori on hi ha `uv`.
   * Creeu primer el directori de registres: `sudo mkdir -p /var/log/wikidata-pylisting && sudo chown "$USER" /var/log/wikidata-pylisting`. Valoreu afegir-hi una regla de `logrotate`.
   * El dijous és una proposta: el dump JSON d'una execució amb data de dilluns sol estar complet dimarts o dimecres. Com que l'script omet els dumps ja processats, una programació diària (`0 2 * * *`) també és segura i agafa cada dump tan bon punt és complet.
   * Si `MAILTO` està definit i la màquina pot enviar correu, el cron envia per correu qualsevol sortida no redirigida. Els errors apareixen al registre com a línies amb data i hora.

## Operacions

* Comprovar l'estat: `tail /var/log/wikidata-pylisting/dump.log` i `cat /data/wikidata/last_processed`.
* Forçar que es torni a processar el dump actual: `rm /data/wikidata/last_processed && ./downloadDump.sh`.
* Veure quin dump s'utilitzaria: `uv run python getDateLastDump.py`.

# Consultes

* Vegeu ./queries

# Referències

* Presentació a Wiki Workshop 2021 https://slides.com/similis/wikiworkshop-2021-cawiki/
* Article en PDF https://wikiworkshop.org/2021/papers/Wiki_Workshop_2021_paper_9.pdf


<blockquote>
Hermoso Pulido, T. Simple Wikidata Analysis for Tracking and Improving Biographies in Catalan Wikipedia. in Companion Proceedings of the Web Conference 2021 582–583 (Association for Computing Machinery, 2021). doi:10.1145/3442442.3452344.
</blockquote>
