#!/usr/bin/env python

import argparse
import json
import pprint
from datetime import datetime

import mwclient
import MySQLdb
import pandas as pd

pp = pprint.PrettyPrinter(indent=4)

# Import JSON configuration
parser = argparse.ArgumentParser(
    description="""Script for generating evolution stats"""
)
parser.add_argument(
    "-c", "--config", help="""Path to a JSON file with configuration options!"""
)
# parser.add_argument("-specific",help="""Specific mode""")
args = parser.parse_args()

host = "ca.wikipedia.org"
user = None
pwd = None
protocol = "https"
data = {}
# autpage = "User:Toniher/Autoritats"
evopagew = "Viquiprojecte:Viquidones/Evolució"

conn = None

if "config" in args:
    if args.config is not None:
        with open(args.config) as json_data_file:
            data = json.load(json_data_file)

if "mw" in data:
    if "host" in data["mw"]:
        host = data["mw"]["host"]
    if "user" in data["mw"]:
        user = data["mw"]["user"]
    if "password" in data["mw"]:
        pwd = data["mw"]["password"]
    if "protocol" in data["mw"]:
        protocol = data["mw"]["protocol"]

if "mysql" in data:
    conn = MySQLdb.connect(
        host=data["mysql"]["host"],
        user=data["mysql"]["user"],
        passwd=data["mysql"]["password"],
        db=data["mysql"]["database"],
        use_unicode=True,
        charset="utf8mb4",
        init_command="SET NAMES utf8mb4",
    )

if "evopagew" in data:
    evopagew = data["evopagew"]

site = mwclient.Site(host, scheme=protocol)
if user and pwd:
    # Login parameters
    site.login(user, pwd)

if conn is None:
    print("CONNECTION PROBLEM")
    exit()

cur = conn.cursor()


def formatWikidata(value):

    value = "[[:d:" + value + "|" + value + "]]"
    return value


def formatCawiki(value):

    text = value.replace("_", " ")
    value = "[[" + value + "|" + text + "]]"
    return value


def printToWiki(toprint, site, summary, targetpage):

    text = toprint

    page = site.pages[targetpage]
    page.edit(text, summary=summary, minor=False, bot=True)

    return True


def printDfoWiki(df, site, summary, targetpage):

    text = ""
    text = text + "\n{| class='wikitable sortable'\n"

    text = text + "! id !! article \n"

    for id, article in df.itertuples(index=False):
        text = (
            text
            + "|-\n| "
            + formatWikidata(str(id))
            + " || "
            + formatCawiki(str(article))
            + "\n"
        )

    text = text + "|}\n"

    page = site.pages[targetpage]
    page.edit(text, summary=summary, minor=False, bot=True)

    return True


def barChart(labels, values, groupname, suffix=""):
    """Bar chart with Mòdul:Chart (Graph extension is disabled in Wikimedia)"""

    if not any(values):
        return ""

    return (
        "{{#invoke:Chart|bar chart|height=250|width=900|colors=purple|group names="
        + groupname
        + "|units suffix="
        + suffix
        + "|group 1="
        + ":".join(str(value) for value in values)
        + "|x legends="
        + ":".join(f"<small>{label}</small>" if label else "" for label in labels)
        + "}}\n"
    )


def prepareListToTable(myList):
    finalList = []

    for el in myList:
        if isinstance(el, float):
            if el == 0:
                finalList.append("0")
            else:
                finalList.append(f"{el:.4f}")
        else:
            finalList.append(str(el))

    return finalList


storehash = dict()

text = ""
extratable = ""
extrawhere = ""

extratable = ", `gender` g "
extrawhere = " and g.id=w.id"
extrasort = " order by cdate"

# Get all bios
bios = pd.read_sql_query(
    "SELECT w.id as id, w.article as article, g.gender as gender, b.cdate as cdate, b.cuser as cuser from `bios` b, `wikidata` w "
    + extratable
    + " where b.article=w.article "
    + extrawhere
    + extrasort,
    conn,
)

# Women = g.gender='Q6581072' We will filter down

bios_count = bios.shape[0]
storehash["bios_count"] = bios_count

bios["cdate"] = pd.to_datetime(bios["cdate"])
bios["year"] = bios["cdate"].dt.year
bios["month"] = bios["cdate"].dt.month
bios["week"] = bios["cdate"].dt.isocalendar().week
# bios["week"] = bios["cdate"].dt.week
bios["weekday"] = bios["cdate"].dt.weekday
# print(bios)

women = bios[bios.gender.eq("Q6581072")]

numarticles = bios.groupby(["year", "month"])["article"].count().reset_index()
numarticles.rename(columns={"article": "num"}, inplace=True)
numarticles["num"] = numarticles["num"].fillna(0)

numarticlesw = women.groupby(["year", "month"])["article"].count().reset_index()
numarticlesw.rename(columns={"article": "num"}, inplace=True)
numarticlesw["num"] = numarticlesw["num"].fillna(0)

merged = pd.merge(
    numarticles, numarticlesw, how="left", on=["year", "month"], suffixes=("", "w")
)
merged["numw"] = merged["numw"].fillna(0)
merged["numw"] = merged["numw"].astype("int64")

# Cumsum here, for avoiding problem merging afterwards
merged["cumsum"] = merged["num"].cumsum()
merged["cumsumw"] = merged["numw"].cumsum()
merged["cumsumw"] = merged["cumsumw"].fillna(0)
merged["cumsumw"] = merged["cumsumw"].astype("int64")

merged["perc"] = merged["numw"] / merged["num"]
merged["perctotal"] = merged["cumsumw"] / merged["cumsum"]

# print(merged.to_records(index=False))

if merged.empty:
    print("NO BIOGRAPHIES WITH DATE AND GENDER: nothing published")
    exit(1)

# Snapshot for last year in weeks
current_month = datetime.now().strftime("%m")
current_year = int(datetime.now().strftime("%Y"))
last_year = current_year - 1

span_year = str(last_year) + "-" + current_month

wnumarticles = bios.groupby(["year", "month", "week"])["article"].count().reset_index()
wnumarticles.rename(columns={"article": "num"}, inplace=True)
wnumarticles["num"] = wnumarticles["num"].fillna(0)

wnumarticlesw = (
    women.groupby(["year", "month", "week"])["article"].count().reset_index()
)
wnumarticlesw.rename(columns={"article": "num"}, inplace=True)
wnumarticlesw["num"] = wnumarticlesw["num"].fillna(0)

wmerged = pd.merge(
    wnumarticles,
    wnumarticlesw,
    how="left",
    on=["year", "month", "week"],
    suffixes=("", "w"),
)

wmerged["yearmonth"] = wmerged["year"].map(str) + "-" + wmerged["month"].map(str)
wmerged["yearmonth"] = pd.to_datetime(wmerged["yearmonth"], format="%Y-%m")
wmerged["numw"] = wmerged["numw"].fillna(0)

# Copy dataframe instead
wlast = wmerged[wmerged["yearmonth"] >= span_year].copy()

wlast["num"] = wlast["num"].astype("int64")
wlast["numw"] = wlast["numw"].astype("int64")

wlast["perc"] = wlast["numw"] / wlast["num"]

wlast = wlast.drop(columns=["yearmonth"])

table = ""
wtable = ""

table = table + "\n{| class='wikitable sortable'\n"
wtable = wtable + "\n{| class='wikitable sortable'\n"

tablecolumns = [
    "any",
    "mes",
    "nombre",
    "nombre - dones",
    "acumulat",
    "acumulat - dones",
    "perc",
    "perc acumulat",
]
wtablecolumns = ["any", "mes", "setmana", "nombre", "nombre - dones", "perc"]

table = table + "! " + " !! ".join(tablecolumns) + "\n"
for row in merged.to_records(index=False):
    prow = row.tolist()
    table = table + "|-\n| " + " || ".join(prepareListToTable(prow)) + "\n"

wtable = wtable + "! " + " !! ".join(wtablecolumns) + "\n"
for row in wlast.to_records(index=False):
    prow = row.tolist()
    wtable = wtable + "|-\n| " + " || ".join(prepareListToTable(prow)) + "\n"

table = table + "|}\n"
wtable = wtable + "|}\n"

# Yearly charts: Mòdul:Chart only draws bars, and there are too many months for them
yearly = merged.groupby("year").agg(
    numw=("numw", "sum"), cumsumw=("cumsumw", "last"), perctotal=("perctotal", "last")
)
years = [int(year) for year in yearly.index]

# Whole weeks, starting on Monday, including those without biographies
weekly = (
    women.dropna(subset=["cdate"])
    .set_index("cdate")["article"]
    .resample("W-MON", label="left", closed="left")
    .count()
)
weekly = weekly[weekly.index >= span_year + "-01"]
# One label every 4 weeks, otherwise they overlap
weeklabels = [
    date.strftime("%d/%m") if i % 4 == 0 else "" for i, date in enumerate(weekly.index)
]

text = text + "\n== Biografies de dones totals ==\n"
text = text + barChart(years, yearly["cumsumw"].tolist(), "Biografies de dones")

text = text + "\n== Biografies de dones per any ==\n"
text = text + barChart(years, yearly["numw"].tolist(), "Biografies noves de dones")

text = text + "\n== Percentatge acumulat per any ==\n"
percs = (yearly["perctotal"] * 100).round(2).tolist()
text = text + barChart(years, percs, "Dones", "%")

text = text + "\n== Biografies de dones per setmana el darrer any ==\n"
text = text + barChart(weeklabels, weekly.tolist(), "Biografies noves de dones")

text = text + "\n\n== Taula historial ==\n" + table
text = text + "\n\n== Taula historial per setmana el darrer any==\n" + wtable
print(text)

printToWiki(text, site, "Actualització evolució biografies", evopagew)
