"""
© 2026 Coach Kamusona — Tous droits réservés.
Collecte quotidienne : enregistre les partants et les arrivées dans le dossier data/.

Lancé automatiquement par GitHub (voir .github/workflows/collecte.yml) :
  - le matin  : python collect.py matin   -> data/AAAA-MM-JJ_matin.csv   (cotes du matin)
  - le soir   : python collect.py soir    -> data/AAAA-MM-JJ_soir.csv    (cotes finales + arrivées)
Chaque ligne porte l'heure exacte de la capture (horodatage) et l'heure de départ :
seules les captures faites AVANT le départ servent à valider le moteur.
"""

import csv
import datetime as dt
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import pmu_client as pmu

DOSSIER = Path(__file__).parent / "data"
COLONNES = [
    "date", "moment", "horodatage", "heure_depart", "reunion", "course", "hippodrome", "pays", "discipline", "distance",
    "partants", "prix", "terrain", "autostart", "quinte", "arrivee",
    "num", "nom", "jockey", "entraineur", "musique", "courses", "victoires", "places",
    "gains_carriere", "cote", "cote_ref", "non_partant", "deferre", "oeilleres",
    "driver_change", "inedit", "place_corde", "poids", "handicap_distance", "incident", "place",
]


def collecter(jour: dt.date, moment: str) -> Path:
    DOSSIER.mkdir(exist_ok=True)
    fichier = DOSSIER / f"{jour.isoformat()}_{moment}.csv"
    courses = pmu.lister_courses(pmu.get_programme(jour))
    lignes = 0
    with fichier.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES, extrasaction="ignore")
        w.writeheader()
        for c in courses:
            try:
                partants = pmu.get_partants(jour, c["reunion"], c["course"])
            except pmu.PMUError as err:
                print(f"R{c['reunion']}C{c['course']} ignorée : {err}")
                continue
            base = {k: c.get(k) for k in COLONNES if k in c}
            base.update({"date": jour.isoformat(), "moment": moment,
                         "horodatage": dt.datetime.now(ZoneInfo("Europe/Paris")).isoformat(timespec="seconds"),
                         "heure_depart": c.get("heure"),
                         "arrivee": "-".join(map(str, c.get("arrivee") or []))})
            for p in partants:
                w.writerow({**base, **p})
                lignes += 1
            time.sleep(0.3)  # rester poli avec le serveur
    print(f"{lignes} lignes écrites dans {fichier}")
    return fichier


if __name__ == "__main__":
    moment = sys.argv[1] if len(sys.argv) > 1 else "soir"
    collecter(dt.datetime.now(ZoneInfo("Europe/Paris")).date(), moment)
