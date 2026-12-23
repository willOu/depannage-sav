#!/usr/bin/env python3
"""Ajoute au texte de recherche (notices-texte-N.json) les notices PDF qui n'y sont pas encore.
À lancer après chaque ajout de notice :  python3 tools/textes-notices.py
Le fichier change de numéro à chaque ajout (il est gardé en cache sur les téléphones) ; sw.js et npdf.js sont mis à jour.
Pages sans texte ou au texte illisible (texte tourné, lettres séparées) : lecture optique (tesseract)."""
import re, subprocess, json, os, glob, tempfile
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
def propre(t): return re.sub(r"\s+", " ", re.sub(r"([.…_\-*]\s?){6,}", " ", t)).strip()
def illisible(t):
    m = [w for w in t.split() if w.isalpha()]
    return len(m) < 8 or sum(len(w) == 1 for w in m) / len(m) > 0.3
def ocr(pdf, p):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", "200", "-gray", "-png", "-singlefile", "-f", str(p), "-l", str(p), pdf, d + "/p"], capture_output=True)
        best = ""
        for rot in (0, 90, 270):
            f = d + "/p.png"
            if rot:
                from PIL import Image
                f = d + "/r.png"; Image.open(d + "/p.png").rotate(rot, expand=True).save(f)
            t = propre(sh("tesseract", f, "-", "-l", "fra+eng", "--psm", "3"))
            s = lambda x: sum(len(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", x))
            if s(t) > s(best): best = t
        return best
ancien = glob.glob("notices-texte-*.json")[0]
T = json.load(open(ancien, encoding="utf-8"))
utiles = re.findall(r'"f": *"(notices/[^"]+\.pdf)"', open("notices.js", encoding="utf-8").read())
manque = [f for f in dict.fromkeys(utiles) if f not in T]
for f in manque:
    pages = [propre(x) for x in sh("pdftotext", f, "-").split("\f")[:-1]]; o = 0
    for i, t in enumerate(pages):
        if illisible(t):
            n = ocr(f, i + 1); o += 1
            if len(n) > 20: pages[i] = n
    T[f] = pages; print(f, len(pages), "pages,", o, "en lecture optique")
if manque:
    n = int(re.search(r"(\d+)\.json$", ancien)[1]); neuf = f"notices-texte-{n + 1}.json"
    json.dump(T, open(neuf, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); os.remove(ancien)
    for j in ("sw.js", "npdf.js"):
        s = open(j, encoding="utf-8").read(); open(j, "w", encoding="utf-8").write(s.replace(ancien, neuf))
    print(ancien, "->", neuf)
else: print("rien à ajouter")
