"""
© 2026 Coach Kamusona — Tous droits réservés.
Le "cerveau" du simulateur : il note chaque cheval sur 100.

Quatre critères, chacun noté de 0 à 100 :
  - forme      : les 5 dernières courses (la "musique")
  - réussite   : taux de victoires et de places sur la carrière
  - gains      : gains moyens par course (niveau des courses disputées)
  - cote       : l'avis des parieurs (plus la cote est basse, mieux c'est)
La note finale est une moyenne pondérée : tu règles les poids dans l'appli.
"""

import re

import pandas as pd

POIDS_PAR_DEFAUT = {"forme": 35, "reussite": 25, "gains": 15, "cote": 25}

# Points selon la place obtenue (0 = au-delà de la 10e place)
POINTS_PLACE = {1: 10, 2: 8, 3: 6.5, 4: 5, 5: 4, 6: 3, 7: 2, 8: 1.5, 9: 1, 0: 0.5}
# Plus la course est récente, plus elle compte
POIDS_RECENCE = [1.0, 0.85, 0.7, 0.55, 0.4]
NOTE_NEUTRE = 40  # note donnée quand on n'a aucune info


# ---------------------------------------------------------------- musique

def lire_musique(musique: str) -> list:
    """'1a3aDa(25)0a' -> [1, 3, 'D', 0]  (de la plus récente à la plus ancienne).

    Chiffre = place (0 = au-delà de 10e). Lettre majuscule = incident :
    D disqualifié, T tombé, A arrêté, R rétrogradé.
    La lettre minuscule qui suit = discipline (a attelé, m monté, p plat...).
    Les (25) indiquent l'année : on les ignore.
    """
    if not musique:
        return []
    texte = re.sub(r"\(\d+\)", "", str(musique))
    resultats = []
    for pos, _disc in re.findall(r"([0-9DTARN])([a-z])", texte):
        resultats.append(int(pos) if pos.isdigit() else pos)
    return resultats


def note_forme(musique: str, nb: int = 5):
    places = lire_musique(musique)[:nb]
    if not places:
        return None
    total = maxi = 0.0
    for i, place in enumerate(places):
        poids = POIDS_RECENCE[i]
        total += poids * (POINTS_PLACE.get(place, 0) if isinstance(place, int) else 0)
        maxi += poids * 10
    return round(100 * total / maxi, 1)


# ---------------------------------------------------------------- réussite

def note_reussite(courses: int, victoires: int, places: int):
    """Taux lissés : un cheval 1 victoire sur 1 course n'a pas 100 %."""
    if not courses:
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


def _explication(ligne: pd.Series) -> str:
    noms = {"n_forme": "en forme", "n_reussite": "régulier",
            "n_gains": "gros gains", "n_cote": "favori des parieurs"}
    forts = [noms[c] for c in noms if ligne[c] >= 70]
    faibles = [noms[c].replace("en forme", "méforme").replace("régulier", "irrégulier")
               .replace("gros gains", "petits gains").replace("favori des parieurs", "peu joué")
               for c in noms if ligne[c] <= 25]
    if forts and faibles:
        return ", ".join(forts) + " · attention : " + ", ".join(faibles)
    if faibles:
        return "attention : " + ", ".join(faibles)
    return ", ".join(forts) if forts else "profil moyen"


# ---------------------------------------------------------------- calcul

def calculer(partants: list[dict], poids: dict | None = None) -> pd.DataFrame:
    """Renvoie un tableau trié du cheval le plus prometteur au moins prometteur."""
    poids = poids or POIDS_PAR_DEFAUT
    df = pd.DataFrame(partants)
    if df.empty:
        return df
    df = df[~df["non_partant"]].copy()
    if df.empty:
        return df

    df["n_forme"] = df["musique"].apply(note_forme)
    df["n_reussite"] = df.apply(
        lambda r: note_reussite(r["courses"], r["victoires"], r["places"]), axis=1)

    gains_par_course = df["gains_carriere"] / df["courses"].where(df["courses"] > 0)
    df["n_gains"] = _rang_en_note(gains_par_course)

    cote = pd.to_numeric(df["cote"], errors="coerce")
    df["n_cote"] = _rang_en_note(1 / cote.where(cote > 0))

    for col in ["n_forme", "n_reussite", "n_gains", "n_cote"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(NOTE_NEUTRE).round(1)

    total_poids = sum(poids.values()) or 1
    df["score"] = (
        df["n_forme"] * poids["forme"]
        + df["n_reussite"] * poids["reussite"]
        + df["n_gains"] * poids["gains"]
        + df["n_cote"] * poids["cote"]
    ) / total_poids
    df["score"] = df["score"].round(1)

    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df.insert(0, "rang", range(1, len(df) + 1))
    df["pourquoi"] = df.apply(_explication, axis=1)
    return df
