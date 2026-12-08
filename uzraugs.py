"""
AndeleMandele uzraugs
---------------------
Pārbauda jaunākos AndeleMandele sludinājumus pēc tavām atslēgām
(iestatijumi.yaml) un atsūta Telegram paziņojumu par jauniem lētiem.

Palaišana:
    python uzraugs.py              # parastā darbība (sūta uz Telegram)
    python uzraugs.py --izmeginat  # tikai izdrukā atbilstošos, neko nesūta
"""

import base64
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup

MAPE = Path(__file__).parent
IESTATIJUMI = MAPE / "iestatijumi.yaml"
REDZETIE = MAPE / "redzetie.json"

VIETNE = "https://www.andelemandele.lv"
PAUZE_SEKUNDES = 3          # pauze starp pieprasījumiem, lai nenoslogotu vietni
MAKS_ATCERETIES = 5000      # cik sludinājumu ID glabāt atmiņā

SESIJA = requests.Session()
SESIJA.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; personigs-sludinajumu-uzraugs/1.0)",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "lv,en;q=0.8",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": VIETNE + "/search/",
})


# ---------------------------------------------------------------- teksts

def normalizet(teksts: str) -> str:
    """Mazie burti, bez garumzīmēm, defises -> atstarpes."""
    teksts = unicodedata.normalize("NFKD", teksts.lower())
    teksts = "".join(c for c in teksts if not unicodedata.combining(c))
    teksts = re.sub(r"[^a-z0-9а-я]+", " ", teksts)
    return f" {teksts.strip()} "


def satur_vardu(teksts: str, vardi, jebkur: bool = False) -> bool:
    """Vai kāds no vārdiem parādās tekstā kā vārda sākums
    (vai jebkurā vietā, ja jebkur=True, piem. "jak" atrod "virsjaka")."""
    for vards in vardi or []:
        v = normalizet(str(vards)).strip()
        if not v:
            continue
        if jebkur and v in teksts:
            return True
        if re.search(r"(?<![a-z0-9])" + re.escape(v), teksts):
            return True
    return False


def nolasit_cenu(teksts: str):
    t = teksts.replace("\xa0", " ").lower()
    if any(x in t for x in ("bez maksas", "atdod", "par velti")):
        return 0.0
    m = re.search(r"\d[\d ]*(?:[.,]\d+)?", t)
    if not m:
        return None
    return float(m.group(0).replace(" ", "").replace(",", "."))


# ---------------------------------------------------------------- vietne

def iegut_sludinajumus(vards: str, max_cena: float):
    """Atgriež jaunāko sludinājumu sarakstu (līdz 48) vienam meklēšanas vārdam."""
    filtrs = {"sr": vards, "order": "created", "price": [0, max_cena]}
    kods = base64.b64encode(json.dumps(filtrs).encode()).decode()
    atb = SESIJA.get(f"{VIETNE}/product-data/", params={"filter": kods}, timeout=30)
    atb.raise_for_status()
    return parsēt_html(atb.json().get("html", ""))


def parsēt_html(html: str):
    zupa = BeautifulSoup(html, "html.parser")
    rezultats = []
    for karte in zupa.select('article[data-role="product-card"]'):
        saite = karte.select_one("a.product-card__link") or karte.select_one('a[href*="/perle/"]')
        cena_el = karte.select_one(".product-card__price")
        if not saite or not cena_el:
            continue
        href = saite.get("href", "")
        m = re.search(r"/perle/(\d+)/([^/]+)/?", href)
        if not m:
            continue
        id_, slug = m.group(1), m.group(2)
        nosaukums = slug.replace("-", " ").strip().capitalize()
        zimols = " ".join(a.get_text(" ", strip=True) for a in karte.select(".product-card__attr a"))
        bilde = None
        liela = karte.select_one('a[data-role="gallery.pic"]')
        if liela and liela.get("href", "").startswith("http"):
            bilde = liela["href"]
        else:
            sikbilde = karte.select_one('[data-role="thumbnail"]')
            stils = sikbilde.get("style", "") if sikbilde else ""
            mb = re.search(r"url\(([^)]+)\)", stils)
            bilde = mb.group(1).strip("'\"") if mb else None
        vecā = karte.select_one(".product-card__old-price")
        rezultats.append({
            "id": id_,
            "nosaukums": nosaukums,
            "zimols": zimols,
            "cena": nolasit_cenu(cena_el.get_text(" ", strip=True)),
            "cena_teksts": cena_el.get_text(" ", strip=True),
            "veca_cena": vecā.get_text(" ", strip=True) if vecā else None,
            "saite": VIETNE + href,
            "bilde": bilde,
        })
    return rezultats


IEVADVARDI = {"pardodu", "sony", "microsoft", "lietota", "lietots", "jauna", "jauns",
              "originala", "original", "originals", "spelu", "game", "igrovaja", "igrovaa"}


def ir_ierice(nosaukums: str, ierice: dict) -> bool:
    """Vai sludinājums ir pati ierīce (konsole), nevis spēle vai piederums.
    Der, ja nosaukumā ir kāds no ierice.vardi (piem. "konsole"), vai ja aiz
    ierīces nosaukuma ir tikai modeļa vārdi (Slim, Pro, 1TB) vai "ar ..."."""
    t = normalizet(nosaukums)
    if satur_vardu(t, ierice.get("vardi"), jebkur=True):
        return True
    vardi = t.split()
    while vardi and vardi[0] in IEVADVARDI:
        vardi = vardi[1:]
    t = " ".join(vardi)
    nosaukumi = sorted((normalizet(str(n)).strip() for n in ierice.get("nosaukumi", [])), key=len, reverse=True)
    for n in nosaukumi:
        if t == n or t.startswith(n + " "):
            atlikums = t[len(n):].split()
            break
    else:
        return False
    if not atlikums or atlikums[0] == "ar":
        return True
    atlauti = {normalizet(str(v)).strip() for v in ierice.get("papildvardi", [])}
    return all(v in atlauti or re.fullmatch(r"\d+(gb|tb)?", v) for v in atlikums)


def atbilst(sludinajums, meklejums) -> bool:
    teksts = normalizet(f"{sludinajums['nosaukums']} {sludinajums['zimols']}")
    cena = sludinajums["cena"]
    if cena is None or cena > float(meklejums["max_cena"]):
        return False
    if not satur_vardu(teksts, meklejums["vardi"]):
        return False
    if meklejums.get("ierice") and not ir_ierice(sludinajums["nosaukums"], meklejums["ierice"]):
        return False
    if meklejums.get("obligati") and not satur_vardu(teksts, meklejums["obligati"], jebkur=True):
        return False
    if satur_vardu(teksts, meklejums.get("izslegt")):
        # izņēmums: piem. "PS4 konsole ar 2 pultīm" ir komplekts, nevis piederums
        if not satur_vardu(normalizet(sludinajums["nosaukums"]), meklejums.get("vienmer_atlaut"), jebkur=True):
            return False
    return True


# ---------------------------------------------------------------- telegram

def telegram(metode: str, dati: dict) -> bool:
    token = os.environ.get("TELEGRAM_TOKEN")
    if not token:
        return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/{metode}", data=dati, timeout=30)
        if not r.ok:
            print(f"  Telegram kļūda ({metode}): {r.status_code} {r.text[:200]}")
        return r.ok
    except requests.RequestException as e:
        print(f"  Telegram kļūda: {e}")
        return False


def html_drosi(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def pazinot(sludinajums, meklejums):
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    cena = html_drosi(sludinajums["cena_teksts"])
    if sludinajums["veca_cena"]:
        cena += f" <s>{html_drosi(sludinajums['veca_cena'])}</s>"
    teksts = (
        f"<b>{html_drosi(meklejums['nosaukums'])}</b>\n"
        f"{html_drosi(sludinajums['nosaukums'])}"
        + (f" · {html_drosi(sludinajums['zimols'])}" if sludinajums["zimols"] else "")
        + f"\n💶 <b>{cena}</b>\n"
        f"<a href=\"{sludinajums['saite']}\">Atvērt sludinājumu</a>"
    )
    if sludinajums["bilde"] and telegram("sendPhoto", {
        "chat_id": chat, "photo": sludinajums["bilde"], "caption": teksts, "parse_mode": "HTML"}):
        return
    telegram("sendMessage", {"chat_id": chat, "text": teksts, "parse_mode": "HTML"})


# ---------------------------------------------------------------- galvenais

def main():
    izmeginat = "--izmeginat" in sys.argv
    iest = yaml.safe_load(IESTATIJUMI.read_text(encoding="utf-8"))
    meklejumi = iest["meklejumi"]

    pirma_reize = not REDZETIE.exists()
    redzetie = [] if pirma_reize else json.loads(REDZETIE.read_text())
    redzeto_kopa = set(redzetie)

    atrasti = {}            # id -> (sludinajums, meklejums)
    pieprasijumi = kludas = kartes_kopa = 0

    for mekl in meklejumi:
        for vards in mekl["vardi"]:
            pieprasijumi += 1
            try:
                saraksts = iegut_sludinajumus(str(vards), float(mekl["max_cena"]))
            except Exception as e:  # tīkls, bloķēšana, mainīta lapa
                kludas += 1
                print(f"! Neizdevās '{vards}': {e}")
                time.sleep(PAUZE_SEKUNDES)
                continue
            kartes_kopa += len(saraksts)
            for s in saraksts:
                if s["id"] not in atrasti and atbilst(s, mekl):
                    atrasti[s["id"]] = (s, mekl)
            time.sleep(PAUZE_SEKUNDES)

    print(f"Pieprasījumi: {pieprasijumi}, kļūdas: {kludas}, sludinājumi: {kartes_kopa}, atbilst: {len(atrasti)}")

    if kludas == pieprasijumi:
        print("Visi pieprasījumi neizdevās — iespējams, vietne bloķē vai nav pieejama.")
        sys.exit(1)
    if kartes_kopa == 0:
        print("Nav atrasts neviens sludinājums — iespējams, AndeleMandele mainīja lapas uzbūvi.")
        sys.exit(1)

    if izmeginat:
        for s, m in atrasti.values():
            jauns = "JAUNS " if s["id"] not in redzeto_kopa else ""
            print(f"{jauns}[{m['nosaukums']}] {s['cena_teksts']:>8}  {s['nosaukums']}  {s['saite']}")
        return

    jauni = [(s, m) for i, (s, m) in atrasti.items() if i not in redzeto_kopa]

    if pirma_reize:
        # Pirmajā reizē nesūtām katru sludinājumu, lai nepiepludinātu telefonu.
        rindas = [f"✅ <b>AndeleMandele uzraugs ieslēgts!</b>\n"
                  f"Šobrīd atbilst {len(atrasti)} sludinājumi. No šī brīža ziņošu tikai par jauniem."]
        for s, m in list(atrasti.values())[:10]:
            rindas.append(f"• <a href=\"{s['saite']}\">{html_drosi(s['nosaukums'])}</a> — {html_drosi(s['cena_teksts'])}")
        telegram("sendMessage", {"chat_id": os.environ.get("TELEGRAM_CHAT_ID"),
                                 "text": "\n".join(rindas), "parse_mode": "HTML",
                                 "disable_web_page_preview": "true"})
    else:
        for s, m in jauni:
            print(f"→ Jauns: {s['nosaukums']} ({s['cena_teksts']})")
            pazinot(s, m)
            time.sleep(1)

    # Atceramies atbilstošos, lai par tiem neziņotu otrreiz.
    # (Ja cena vēlāk nokrīt zem limita, sludinājums tiks paziņots kā jauns.)
    for i in atrasti:
        if i not in redzeto_kopa:
            redzetie.append(i)
            redzeto_kopa.add(i)
    REDZETIE.write_text(json.dumps(redzetie[-MAKS_ATCERETIES:]))


if __name__ == "__main__":
    main()
