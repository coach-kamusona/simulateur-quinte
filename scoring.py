"""
© 2026 Coach Kamusona — Tous droits réservés.
Le "cerveau" du simulateur : il note chaque cheval sur 100.

Cinq critères, chacun noté de 0 à 100 :
  - forme      : les 5 dernières courses (la "musique")
  - réussite   : taux de victoires et de places sur la carrière
  - gains      : gains moyens par course (niveau des courses disputées)
  - cote       : l'avis des parieurs (plus la cote est basse, mieux c'est)
  - aptitude   : ses résultats dans la même discipline (attelé, plat, haies...)
La note finale est une moyenne pondérée : tu règles les poids dans l'appli.
Un bonus "Mon avis" (0 à 10) peut s'ajouter quand tu saisis toi-même une course.
"""

import re

import pandas as pd

POIDS_PAR_DEFAUT = {"forme": 30, "reussite": 20, "gains": 15, "cote": 20, "aptitude": 15}

# Points selon la place obtenue (0 = au-delà de la 10e place)
POINTS_PLACE = {1: 10, 2: 8, 3: 6.5, 4: 5, 5: 4, 6: 3, 7: 2, 8: 1.5, 9: 1, 0: 0.5}
# Plus la course est récente, plus elle compte
POIDS_RECENCE = [1.0, 0.85, 0.7, 0.55, 0.4, 0.3, 0.25, 0.2]
NOTE_NEUTRE = 40  # note donnée quand on n'a aucune info

# Lettre de la musique selon la discipline
LETTRE_DISCIPLINE = {"attelé": "a", "monté": "m", "plat": "p", "haies": "h",
                     "steeple": "s", "cross": "c"}

COLONNES = {"num": None, "nom": "?", "jockey": "", "entraineur": "", "musique": "",
            "courses": 0, "victoires": 0, "places": 0, "gains_carriere": 0.0,
            "cote": None, "non_partant": False, "avis": None}


# ---------------------------------------------------------------- musique

def lire_musique_detail(musique) -> list[tuple]:
    """'1a3pDa(25)0a' -> [(1,'a'), (3,'p'), ('D','a'), (0,'a')], du plus récent au plus ancien.

    Chiffre = place (0 = au-delà de 10e). Lettre majuscule = incident :
    D disqualifié, T tombé, A arrêté, R rétrogradé.
    La lettre minuscule = discipline (a attelé, m monté, p plat, h haies, s steeple, c cross).
    Les (25) indiquent l'année : on les ignore.
    """
    if not musique or not isinstance(musique, str):
        return []
    texte = re.sub(r"\(\d+\)", "", musique)
    return [(int(p) if p.isdigit() else p, d)
            for p, d in re.findall(r"([0-9DTARN])([a-z])", texte)]


def lire_musique(musique) -> list:
    return [p for p, _d in lire_musique_detail(musique)]


def _points(place) -> float:
    return POINTS_PLACE.get(place, 0) if isinstance(place, int) else 0


def note_forme(musique, nb: int = 5):
    places = lire_musique(musique)[:nb]
    if not places:
        return None
    total = maxi = 0.0
    for i, place in enumerate(places):
        poids = POIDS_RECENCE[i]
        total += poids * _points(place)
        maxi += poids * 10
    return round(100 * total / maxi, 1)


def note_aptitude(musique, discipline: str | None, nb: int = 8):
    """Résultats du cheval dans la discipline de la course du jour."""
    lettre = LETTRE_DISCIPLINE.get(str(discipline or "").strip().lower())
    detail = lire_musique_detail(musique)[:nb]
    if not lettre or not detail:
        return None
    dans_disc = [(i, p) for i, (p, d) in enumerate(detail) if d == lettre]
    if not dans_disc:
        return 25.0  # n'a jamais couru récemment dans cette discipline
    total = sum(POIDS_RECENCE[i] * _points(p) for i, p in dans_disc)
    maxi = sum(POIDS_RECENCE[i] * 10 for i, _p in dans_disc)
    return round(100 * total / maxi, 1)


# ---------------------------------------------------------------- réussite

def note_reussite(courses, victoires, places):
    """Taux lissés : un cheval 1 victoire sur 1 course n'a pas 100 %."""
    try:
        courses, victoires, places = float(courses or 0), float(victoires or 0), float(places or 0)
    except (TypeError, ValueError):
        return None
    if courses <= 0:
        return None
    k = 5  # "courses fictives" moyennes ajoutées pour lisser
    taux_v = (victoires + k * 0.10) / (courses + k)
    taux_p = (places + k * 0.35) / (courses + k)
    note = 100 * (0.5 * min(taux_v / 0.35, 1) + 0.5 * min(taux_p / 0.75, 1))
    return round(note, 1)


# ---------------------------------------------------------------- utilitaires

def _rang_en_note(serie: pd.Series) -> pd.Series:
    """Classe les chevaux entre eux : le meilleur = 100, le moins bon = 0."""
    valides = serie.dropna()
    if len(valides) <= 1:
        return serie.where(serie.isna(), 100.0)
    return (valides.rank(method="average") - 1) / (len(valides) - 1) * 100


NOMS_FORTS = {"n_forme": "en forme", "n_reussite": "régulier", "n_gains": "gros gains",
              "n_cote": "favori des parieurs", "n_aptitude": "à l'aise dans la discipline"}
NOMS_FAIBLES = {"n_forme": "méforme", "n_reussite": "irrégulier", "n_gains": "petits gains",
                "n_cote": "peu joué", "n_aptitude": "peu d'expérience dans la discipline"}


def _explication(ligne: pd.Series) -> str:
    forts = [NOMS_FORTS[c] for c in NOMS_FORTS if ligne[c] >= 70]
    faibles = [NOMS_FAIBLES[c] for c in NOMS_FAIBLES if ligne[c] <= 25]
    if forts and faibles:
        return ", ".join(forts) + " · attention : " + ", ".join(faibles)
    if faibles:
        return "attention : " + ", ".join(faibles)
    return ", ".join(forts) if forts else "profil moyen"


# ---------------------------------------------------------------- calcul

def calculer(partants: list[dict], poids: dict | None = None,
             discipline: str | None = None) -> pd.DataFrame:
    """Renvoie un tableau trié du cheval le plus prometteur au moins prometteur."""
    poids = {**POIDS_PAR_DEFAUT, **(poids or {})}
    df = pd.DataFrame(partants)
    if df.empty:
        return df
    for col, defaut in COLONNES.items():
        if col not in df.columns:
            df[col] = defaut
    for col in ["courses", "victoires", "places", "gains_carriere"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    df["non_partant"] = df["non_partant"].fillna(False).astype(bool)
    df = df[~df["non_partant"]].copy()
    if df.empty:
        return df

    df["n_forme"] = df["musique"].apply(note_forme)
    df["n_reussite"] = df.apply(
        lambda r: note_reussite(r["courses"], r["victoires"], r["places"]), axis=1)
    df["n_aptitude"] = df["musique"].apply(lambda m: note_aptitude(m, discipline))

    gains_par_course = df["gains_carriere"] / df["courses"].where(df["courses"] > 0)
    df["n_gains"] = _rang_en_note(gains_par_course)

    cote = pd.to_numeric(df["cote"], errors="coerce")
    df["n_cote"] = _rang_en_note(1 / cote.where(cote > 0))

    for col in ["n_forme", "n_reussite", "n_gains", "n_cote", "n_aptitude"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(NOTE_NEUTRE).round(1)

    total_poids = sum(poids.values()) or 1
    df["score"] = (
        df["n_forme"] * poids["forme"]
        + df["n_reussite"] * poids["reussite"]
        + df["n_gains"] * poids["gains"]
        + df["n_cote"] * poids["cote"]
        + df["n_aptitude"] * poids["aptitude"]
    ) / total_poids

    # Bonus "Mon avis" (0 à 10, 5 = neutre) : jusqu'à ±10 points
    avis = pd.to_numeric(df["avis"], errors="coerce").clip(0, 10)
    df["score"] = (df["score"] + ((avis - 5) * 2).fillna(0)).clip(0, 100).round(1)

    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df.insert(0, "rang", range(1, len(df) + 1))
    df["pourquoi"] = df.apply(_explication, axis=1)
    return df


# ---------------------------------------------------------------- risque de faute

def taux_faute(musique, nb: int = 10) -> float:
    """Part des courses récentes terminées par un incident (D, A, T, R), lissée.

    Sert de probabilité d'élimination dans la simulation : un cheval souvent
    disqualifié peut tout gagner… ou ne pas finir.
    """
    places = lire_musique(musique)[:nb]
    k, base = 4, 0.04  # 4 "courses fictives" à 4 % de fautes pour lisser
    fautes = sum(1 for p in places if not isinstance(p, int))
    return round(min((fautes + k * base) / (len(places) + k), 0.45), 3)
