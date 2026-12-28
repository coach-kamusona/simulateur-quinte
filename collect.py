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
    provisoire = fichier.with_suffix(".tmp")          # on ne remplace l'ancien fichier que si tout a marché
    courses = pmu.lister_courses(pmu.get_programme(jour))
    lignes = 0
    with provisoire.open("w", newline="", encoding="utf-8") as f:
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
    provisoire.replace(fichier)
    print(f"{lignes} lignes écrites dans {fichier}")
    return fichier


def jour_du_soir(maintenant: dt.datetime) -> dt.date:
    """GitHub lance souvent la collecte du soir après minuit : avant 6 h, c'est encore la veille."""
    return (maintenant - dt.timedelta(days=1)).date() if maintenant.hour < 6 else maintenant.date()


def soir_vide(jour: str) -> bool:
    """Vrai si le fichier du soir manque ou ne contient aucune arrivée."""
    f = DOSSIER / f"{jour}_soir.csv"
    if not f.exists():
        return True
    with f.open(encoding="utf-8") as h:
        return not any((ligne.get("arrivee") or "").strip() for ligne in csv.DictReader(h))


def rattraper(avant: dt.date, nb: int = 6) -> None:
    """Reprend les soirs ratés (les plus récents d'abord), quelques-uns à chaque passage."""
    jours = sorted((f.name[:10] for f in DOSSIER.glob("*_matin.csv")), reverse=True)
    for j in [j for j in jours if j < avant.isoformat() and soir_vide(j)][:nb]:
        try:
            collecter(dt.date.fromisoformat(j), "soir")
        except pmu.PMUError as err:
            print(f"{j} non rattrapé : {err}")


def executer(moment: str, maintenant: dt.datetime) -> None:
    """Le matin aussi, on rattrape les soirs ratés. Lancé avant 6 h, c'est toujours la collecte du soir en retard."""
    if moment == "soir" or maintenant.hour < 6:
        jour = jour_du_soir(maintenant)
        collecter(jour, "soir")
    else:
        jour = maintenant.date()
        collecter(jour, "matin")
    rattraper(jour)


if __name__ == "__main__":
    moment = sys.argv[1] if len(sys.argv) > 1 else "soir"
    executer(moment, dt.datetime.now(ZoneInfo("Europe/Paris")))
