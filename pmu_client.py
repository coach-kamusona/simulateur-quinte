"""
© 2026 Coach Kamusona — Tous droits réservés.
Récupération des courses du jour depuis les données publiques du PMU.

Attention : ces adresses sont celles qu'utilisent le site et l'appli du PMU.
Ce n'est PAS une API officielle documentée : elle peut changer sans prévenir.
Usage personnel uniquement.
"""

import datetime as dt
from zoneinfo import ZoneInfo

import requests

BASE_URL = "https://online.turfinfo.api.pmu.fr/rest/client/1/programme"
PARIS = ZoneInfo("Europe/Paris")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (simulateur-quinte, prototype personnel)",
    "Accept": "application/json",
}
TIMEOUT = 15  # secondes


class PMUError(Exception):
    """Erreur lisible quand le PMU ne répond pas comme prévu."""


def _date_pmu(jour: dt.date) -> str:
    return jour.strftime("%d%m%Y")  # le PMU attend JJMMAAAA


def _get_json(url: str) -> dict:
    try:
        rep = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise PMUError(f"Impossible de joindre le PMU ({exc.__class__.__name__}).") from exc
    if rep.status_code == 204 or not rep.content:
        raise PMUError("Le PMU n'a renvoyé aucune donnée pour cette date.")
    if rep.status_code != 200:
        raise PMUError(f"Le PMU a répondu avec le code {rep.status_code}.")
    try:
        return rep.json()
    except ValueError as exc:
        raise PMUError("La réponse du PMU est illisible.") from exc


def _heure(ms_epoch) -> str:
    if not ms_epoch:
        return "?"
    try:
        return dt.datetime.fromtimestamp(ms_epoch / 1000, tz=PARIS).strftime("%H:%M")
    except (TypeError, ValueError, OSError):
        return "?"


# ---------------------------------------------------------------- programme

def get_programme(jour: dt.date) -> list[dict]:
    """Renvoie la liste brute des réunions du jour."""
    data = _get_json(f"{BASE_URL}/{_date_pmu(jour)}")
    return (data.get("programme") or {}).get("reunions") or []


def lister_courses(reunions: list[dict]) -> list[dict]:
    """Aplatit le programme en une liste simple de courses."""
    courses = []
    for reunion in reunions:
        num_r = reunion.get("numOfficiel") or reunion.get("numExterne")
        hippo = reunion.get("hippodrome") or {}
        nom_hippo = hippo.get("libelleCourt") or hippo.get("libelleLong") or "?"
        for c in reunion.get("courses") or []:
            types_paris = [str(p.get("typePari", "")) for p in c.get("paris") or []]
            courses.append({
                "reunion": num_r,
                "course": c.get("numOrdre") or c.get("numExterne"),
                "hippodrome": nom_hippo.title(),
                "nom": (c.get("libelle") or c.get("libelleCourt") or "").title(),
                "discipline": (c.get("discipline") or c.get("specialite") or "").title(),
                "distance": c.get("distance"),
                "partants": c.get("nombreDeclaresPartants"),
                "heure": _heure(c.get("heureDepart")),
                "quinte": any("QUINTE" in t for t in types_paris),
                "terminee": str(c.get("statut", "")).startswith("FIN")
                            or bool(c.get("ordreArrivee")),
            })
    courses.sort(key=lambda x: (x["heure"], x["reunion"] or 0, x["course"] or 0))
    return courses


# ---------------------------------------------------------------- partants

def get_partants(jour: dt.date, reunion: int, course: int) -> list[dict]:
    """Renvoie les partants d'une course, sous une forme simple et propre."""
    url = f"{BASE_URL}/{_date_pmu(jour)}/R{reunion}/C{course}/participants"
    data = _get_json(url)
    return [normaliser_partant(p) for p in data.get("participants") or []]


def normaliser_partant(p: dict) -> dict:
    gains = p.get("gainsParticipant") or {}
    cote = ((p.get("dernierRapportDirect") or {}).get("rapport")
            or (p.get("dernierRapportReference") or {}).get("rapport"))
    return {
        "num": p.get("numPmu"),
        "nom": (p.get("nom") or "?").title(),
        "age": p.get("age"),
        "sexe": p.get("sexe"),
        "jockey": (p.get("driver") or p.get("jockey") or "").title(),
        "entraineur": (p.get("entraineur") or "").title(),
        "musique": p.get("musique") or "",
        "courses": p.get("nombreCourses") or 0,
        "victoires": p.get("nombreVictoires") or 0,
        "places": p.get("nombrePlaces") or 0,
        # Le PMU donne les gains en centimes
        "gains_carriere": (gains.get("gainsCarriere") or 0) / 100,
        "cote": cote,
        "non_partant": str(p.get("statut", "")).upper() == "NON_PARTANT",
    }
