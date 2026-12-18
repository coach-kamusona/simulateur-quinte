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


DRAPEAUX = {
    "FRA": "🇫🇷", "GBR": "🇬🇧", "IRL": "🇮🇪", "USA": "🇺🇸", "AUS": "🇦🇺", "CHL": "🇨🇱",
    "DEU": "🇩🇪", "GER": "🇩🇪", "SWE": "🇸🇪", "BEL": "🇧🇪", "ITA": "🇮🇹", "ESP": "🇪🇸",
    "ZAF": "🇿🇦", "HKG": "🇭🇰", "JPN": "🇯🇵", "ARG": "🇦🇷", "URY": "🇺🇾", "BRA": "🇧🇷",
    "NOR": "🇳🇴", "DNK": "🇩🇰", "FIN": "🇫🇮", "NLD": "🇳🇱", "CHE": "🇨🇭", "AUT": "🇦🇹",
    "MAR": "🇲🇦", "ARE": "🇦🇪", "SAU": "🇸🇦", "QAT": "🇶🇦", "SGP": "🇸🇬", "CAN": "🇨🇦",
    "MUS": "🇲🇺", "NZL": "🇳🇿", "PER": "🇵🇪", "MEX": "🇲🇽", "TUR": "🇹🇷", "POL": "🇵🇱",
}

DISCIPLINES = {
    "ATTELE": "Attelé", "MONTE": "Monté", "PLAT": "Plat", "HAIE": "Haies",
    "STEEPLECHASE": "Steeple", "STEEPLE": "Steeple", "CROSS": "Cross",
}

# Types de paris reconnus (mot-clé cherché dans le "typePari" du PMU)
CLES_PARIS = ["QUINTE", "QUARTE", "TIERCE", "TRIO", "SUPER_QUATRE",
              "DEUX_SUR_QUATRE", "MULTI", "COUPLE", "SIMPLE"]


def _paris_disponibles(course: dict) -> set:
    types = [str(p.get("typePari", "")).upper() for p in course.get("paris") or []]
    return {cle for cle in CLES_PARIS if any(cle in t for t in types)}


def _corde(valeur) -> str:
    v = str(valeur or "").upper()
    if "GAUCHE" in v:
        return "Corde à gauche"
    if "DROITE" in v:
        return "Corde à droite"
    return ""


def _arrivee(ordre) -> list[int]:
    """[[3],[7],[1,12]] (ex-aequo possibles) -> [3, 7, 1, 12]"""
    sortie = []
    for groupe in ordre or []:
        for n in (groupe if isinstance(groupe, list) else [groupe]):
            try:
                sortie.append(int(n))
            except (TypeError, ValueError):
                pass
    return sortie


def _autostart(c: dict):
    """True = autostart, False = volte, None = inconnu."""
    brut = " ".join(str(c.get(k) or "") for k in ("typeDepart", "conditions", "libelleCourt")).upper()
    if "AUTOSTART" in brut or "AUTO-START" in brut:
        return True
    if "VOLTE" in brut:
        return False
    return None


def lister_courses(reunions: list[dict]) -> list[dict]:
    """Aplatit le programme en une liste simple de courses (France + étranger)."""
    courses = []
    for reunion in reunions:
        num_r = reunion.get("numOfficiel") or reunion.get("numExterne")
        hippo = reunion.get("hippodrome") or {}
        nom_hippo = hippo.get("libelleCourt") or hippo.get("libelleLong") or "?"
        pays = reunion.get("pays") or {}
        code_pays = str(pays.get("code") or "").upper()
        for c in reunion.get("courses") or []:
            disc_brute = str(c.get("discipline") or c.get("specialite") or "").upper()
            terrain = (c.get("penetrometre") or {}).get("intitule") or ""
            paris = _paris_disponibles(c)
            courses.append({
                "reunion": num_r,
                "course": c.get("numOrdre") or c.get("numExterne"),
                "hippodrome": nom_hippo.title(),
                "pays": code_pays,
                "pays_nom": str(pays.get("libelle") or "").title(),
                "drapeau": DRAPEAUX.get(code_pays, "🌍"),
                "france": code_pays in ("FRA", ""),
                "nom": (c.get("libelle") or c.get("libelleCourt") or "").title(),
                "discipline": DISCIPLINES.get(disc_brute, disc_brute.title()),
                "distance": c.get("distance"),
                "partants": c.get("nombreDeclaresPartants"),
                "prix": c.get("montantPrix"),
                "terrain": str(terrain).capitalize(),
                "corde": _corde(c.get("corde")),
                "heure": _heure(c.get("heureDepart")),
                "paris": sorted(paris),
                "quinte": "QUINTE" in paris,
                "terminee": str(c.get("statut", "")).startswith("FIN")
                            or bool(c.get("ordreArrivee")),
                "arrivee": _arrivee(c.get("ordreArrivee")),
                "autostart": _autostart(c),
            })
    courses.sort(key=lambda x: (x["heure"], x["reunion"] or 0, x["course"] or 0))
    return courses


# ---------------------------------------------------------------- partants

def get_partants(jour: dt.date, reunion: int, course: int) -> list[dict]:
    """Renvoie les partants d'une course, sous une forme simple et propre."""
    url = f"{BASE_URL}/{_date_pmu(jour)}/R{reunion}/C{course}/participants"
    data = _get_json(url)
    partants, vus = [], set()
    for p in data.get("participants") or []:
        n = normaliser_partant(p)
        if n.get("num") in vus:          # numéro en double : on garde le premier
            continue
        vus.add(n.get("num"))
        partants.append(n)
    return partants


def _texte(v) -> str:
    return str(v or "").upper()


def _poids_kg(p: dict):
    for cle in ("handicapPoids", "poidsConditionMonte"):
        v = p.get(cle)
        if isinstance(v, (int, float)) and v > 0:
            return v / 10 if v > 200 else float(v)  # le PMU donne souvent 570 pour 57,0 kg
    return None


def est_non_partant(p: dict) -> bool:
    """Non-partant officiel, quelle que soit la façon dont le PMU l'écrit (statut, incident, drapeau…)."""
    textes = " ".join(str(p.get(k, "")) for k in ("statut", "incident", "statutParticipant", "etat")).upper()
    if "NON_PARTANT" in textes or "NON PARTANT" in textes or "NONPARTANT" in textes or "RETIRE" in textes:
        return True
    return any(bool(p.get(k)) for k in ("estNonPartant", "nonPartant", "isNonPartant", "retire"))


def normaliser_partant(p: dict) -> dict:
    gains = p.get("gainsParticipant") or {}
    direct = p.get("dernierRapportDirect") or {}
    reference = p.get("dernierRapportReference") or {}
    cote = direct.get("rapport") or reference.get("rapport")
    deferre = _texte(p.get("deferre"))
    oeil = _texte(p.get("oeilleres"))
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
        "cote_ref": reference.get("rapport"),  # cote de référence (souvent celle du matin)
        "non_partant": est_non_partant(p),
        "incident": str(p.get("incident") or ""),           # TOMBE, ARRETE, DISQUALIFIE…
        "place": p.get("ordreArrivee"),                      # place à l'arrivée (si la course est finie)
        # Signaux (vides si le PMU ne les fournit pas)
        "deferre": deferre,
        "d4": "ANTERIEURS_POSTERIEURS" in deferre or "4" in deferre,
        "oeilleres": bool(oeil) and "SANS" not in oeil,
        "driver_change": bool(p.get("driverChange")),
        "inedit": bool(p.get("indicateurInedit")),
        "place_corde": p.get("placeCorde"),
        "poids": _poids_kg(p),
        "handicap_distance": p.get("handicapDistance"),
    }
