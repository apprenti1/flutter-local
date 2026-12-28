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
import time
from pathlib import Path

import httpx

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))
os.chdir(SERVER_DIR)
import config  # noqa: E402

# Catégories Commons à essayer (dans l'ordre) → noms des photos de seed_data.py.
# On passe par les catégories : la recherche plein texte de Commons est souvent saturée.
CATEGORIES = [
    (["Views from Le Perchoir", "Rooftops of Paris", "Roofs of Paris"], ["roof1", "roof2", "roof3", "roof4"]),
    (["Latte art", "Coffee cups"], ["coffee1", "coffee2", "coffee3"]),
    (["Rue Dénoyez"], ["graff1", "graff2", "graff3"]),
    (["Parc des Buttes-Chaumont"], ["park1", "park2", "park3"]),
    (["Le Train Bleu"], ["resto1", "resto2", "resto3"]),
    (["Canal Saint-Martin"], ["canal1", "canal2", "canal3"]),
    (["Stairs of Sacré-Cœur Basilica", "Sacré-Cœur Basilica"], ["sacre1"]),
    (["Grand Bassin (Jardin du Luxembourg)", "Jardin du Luxembourg"], ["lux1", "lux2"]),
    (["Invader (artist)"], ["invader1", "invader2"]),
    (["Pont Alexandre-III"], ["bridge1", "bridge2"]),
    (["Marché des Enfants-Rouges", "Marché des Enfants Rouges"], ["market1", "market2", "market3"]),
    (["Shop windows in Paris", "Coffee cups"], ["promo1"]),
]

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "SpotShareDemoSeed/1.0 (projet etudiant; photos de demonstration)"}


def _get(client: httpx.Client, params: dict) -> dict:
    """Appel à l'API Commons, avec une pause (on reste poli) et des reprises sur 429."""
    for attempt in range(5):
        time.sleep(1 + attempt * 3)
        response = client.get(API, params={"format": "json", **params})
        if response.status_code != 429:
            response.raise_for_status()
            return response.json()
    response.raise_for_status()
    return {}


def photos_of(client: httpx.Client, category: str) -> list[dict]:
    data = _get(client, {
        "action": "query", "generator": "categorymembers", "gcmtitle": f"Category:{category}",
        "gcmtype": "file", "gcmlimit": 50, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1080,
    })
    good = []
    for page in data.get("query", {}).get("pages", {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        # Photos JPEG seulement (pas les cartes SVG ni les plans), assez grandes
        if info.get("width", 0) >= 900 and page["title"].lower().endswith((".jpg", ".jpeg")) and info.get("thumburl"):
            good.append({"title": page["title"], "info": info})
    return sorted(good, key=lambda g: g["title"])


def main() -> None:
    out = config.UPLOAD_DIR / "demo"
    out.mkdir(parents=True, exist_ok=True)
    credits = {}
    with httpx.Client(headers=HEADERS, timeout=30, follow_redirects=True) as client:
        for categories, names in CATEGORIES:
            results = []
            for category in categories:
                results = photos_of(client, category)
                if results:
                    break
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
