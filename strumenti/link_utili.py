#!/usr/bin/env python3
"""Rigenera l'elenco della pagina /link-utili/ a partire da dati/link-utili.json.

Netlify lo esegue a ogni pubblicazione (vedi netlify.toml). Se il file dei link
contiene un errore, lo script si ferma con un messaggio in italiano: Netlify
non pubblica la modifica e il sito resta com'era.

Uso in locale:  python3 strumenti/link_utili.py
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATI = ROOT / "dati" / "link-utili.json"
PAGINA = ROOT / "link-utili" / "index.html"
INIZIO, FINE = "<!-- LINK-UTILI:INIZIO -->", "<!-- LINK-UTILI:FINE -->"
CAMPI = ("etichetta", "titolo", "descrizione", "url")


def errore(msg):
    sys.exit("ERRORE nel file dati/link-utili.json: " + msg)


def testo_link(url):
    if url.startswith("/"):
        return "Apri →"
    host = re.sub(r"^https?://", "", url).split("/")[0].lower()
    if host.startswith("www."):
        host = host[4:]
    if host in ("drive.google.com", "docs.google.com"):
        return "Google Drive ↗"
    return host + " ↗"


def scheda(link, dove):
    for campo in CAMPI:
        valore = link.get(campo)
        if not isinstance(valore, str) or not valore.strip():
            errore('manca il campo "%s" (%s)' % (campo, dove))
    url = link["url"].strip()
    if not (url.startswith("https://") or url.startswith("/")):
        errore('l\'url deve iniziare con https:// oppure con / (%s): %s' % (dove, url))
    esterno = url.startswith("https://")
    attr = ' target="_blank" rel="noopener"' if esterno else ""
    e = lambda s: html.escape(s.strip(), quote=True)
    fondo = link.get("testo_link") or testo_link(url)
    return ('      <a class="lk" href="%s"%s><span class="lk-k">%s</span><b>%s</b><span>%s</span><i>%s</i></a>'
            % (e(url), attr, e(link["etichetta"]), e(link["titolo"]), e(link["descrizione"]), e(fondo)))


def genera(dati):
    sezioni = dati.get("sezioni")
    if not isinstance(sezioni, list) or not sezioni:
        errore('serve un elenco "sezioni" con almeno una sezione')
    blocchi = []
    for i, sez in enumerate(sezioni, 1):
        titolo = sez.get("titolo") if isinstance(sez, dict) else None
        if not isinstance(titolo, str) or not titolo.strip():
            errore("la sezione n. %d non ha un titolo" % i)
        links = sez.get("link")
        if not isinstance(links, list) or not links:
            errore('la sezione "%s" non ha link' % titolo)
        schede = [scheda(l if isinstance(l, dict) else {}, 'sezione "%s", link n. %d' % (titolo, j)) for j, l in enumerate(links, 1)]
        blocchi.append('  <div class="lk-group rv">\n    <h2>%s</h2>\n    <div class="lk-grid">\n%s\n    </div>\n  </div>'
                       % (html.escape(titolo.strip()), "\n".join(schede)))
    return "\n".join(blocchi)


def main(dati_path=DATI, pagina_path=PAGINA):
    try:
        dati = json.loads(Path(dati_path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errore("il file non è scritto correttamente alla riga %d, colonna %d (%s). "
               "Controlla virgole, virgolette e parentesi vicino a quel punto." % (exc.lineno, exc.colno, exc.msg))
    pagina = Path(pagina_path).read_text(encoding="utf-8")
    if INIZIO not in pagina or FINE not in pagina:
        sys.exit("ERRORE: nella pagina link-utili/index.html mancano i segnaposto %s e %s" % (INIZIO, FINE))
    prima, resto = pagina.split(INIZIO, 1)
    _, dopo = resto.split(FINE, 1)
    nuova = prima + INIZIO + "\n" + genera(dati) + "\n  " + FINE + dopo
    Path(pagina_path).write_text(nuova, encoding="utf-8")
    n = sum(len(s["link"]) for s in dati["sezioni"])
    print("Link utili aggiornati: %d link in %d sezioni." % (n, len(dati["sezioni"])))


if __name__ == "__main__":
    main(*sys.argv[1:3])
