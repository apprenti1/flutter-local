"""Télécharge de vraies photos des lieux de démo depuis Wikimedia Commons.

Les données de démo (seed_data.py) utilisaient des photos aléatoires : un pont
de New York pour la rue Dénoyez… Ce script cherche, pour chaque photo, une image
libre du vrai lieu et la range dans UPLOAD_DIR/demo/<nom>.jpg (servie par l'API
sous PUBLIC_URL/uploads/demo/). seed_data.photo() les utilise quand elles existent.

    python scripts/demo_photos.py        # puis relancer seed.py

Les auteurs et licences sont listés dans UPLOAD_DIR/demo/CREDITS.json.
"""
import json
import os
import sys
from pathlib import Path

import httpx

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))
os.chdir(SERVER_DIR)
import config  # noqa: E402

# Recherche Commons → noms des photos de seed_data.py (une image différente par nom)
QUERIES = {
    "Le Perchoir Paris rooftop terrace": ["roof1", "roof2", "roof3", "roof4"],
    "café latte art cup": ["coffee1", "coffee2", "coffee3"],
    "Rue Dénoyez graffiti": ["graff1", "graff2", "graff3"],
    "Parc des Buttes-Chaumont": ["park1", "park2", "park3"],
    "Le Train Bleu restaurant Gare de Lyon": ["resto1", "resto2", "resto3"],
    "Canal Saint-Martin Paris": ["canal1", "canal2", "canal3"],
    "Sacré-Cœur Montmartre escaliers": ["sacre1"],
    "Jardin du Luxembourg bassin": ["lux1", "lux2"],
    "Space Invader mosaic Paris": ["invader1", "invader2"],
    "Pont Alexandre III": ["bridge1", "bridge2"],
    "Marché des Enfants Rouges": ["market1", "market2", "market3"],
    "shop window sale sign": ["promo1"],
}
# Si la recherche précise ne donne rien, une plus large
FALLBACK = {"Le Perchoir Paris rooftop terrace": "Paris rooftops view"}

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "SpotShareDemoSeed/1.0 (projet etudiant; photos de demonstration)"}


def search(client: httpx.Client, query: str) -> list[dict]:
    response = client.get(API, params={
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": 30,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1080,
    })
    response.raise_for_status()
    pages = sorted(response.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    good = []
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("width", 0) >= 900 and info.get("thumburl", "").lower().endswith((".jpg", ".jpeg")):
            good.append({"title": page["title"], "info": info})
    return good


def main() -> None:
    out = config.UPLOAD_DIR / "demo"
    out.mkdir(parents=True, exist_ok=True)
    credits = {}
    with httpx.Client(headers=HEADERS, timeout=30, follow_redirects=True) as client:
        for query, names in QUERIES.items():
            results = search(client, query) or search(client, FALLBACK.get(query, query))
            for name, result in zip(names, results):
                info = result["info"]
                (out / f"{name}.jpg").write_bytes(client.get(info["thumburl"]).content)
                meta = info.get("extmetadata", {})
                credits[name] = {
                    "file": result["title"],
                    "author": meta.get("Artist", {}).get("value", ""),
                    "license": meta.get("LicenseShortName", {}).get("value", ""),
                    "source": info.get("descriptionurl"),
                }
                print(f"{name:10} ← {result['title']}")
            for name in names[len(results):]:
                print(f"{name:10} : aucune image trouvée (photo aléatoire gardée)")
    (out / "CREDITS.json").write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
