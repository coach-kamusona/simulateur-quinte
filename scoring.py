"""
© 2026 Coach Kamusona — Tous droits réservés.
Notation des chevaux (0 à 100) pour le simulateur Coach Kamusona.

Cinq critères, chacun noté de 0 à 100 :
  - forme      : résultats récents issus de la musique
  - reussite   : taux de victoires et de places lissés sur la carrière
  - gains      : gains moyens par course (rang entre partants)
  - cote       : probabilité implicite tirée de la cote (si elle est connue)
  - aptitude   : résultats récents dans la discipline de la course

Une donnée manquante n'est jamais comptée comme une mauvaise performance :
la note finale est la moyenne pondérée des seuls critères connus.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

POIDS_PAR_DEFAUT: dict[str, float] = {
    "forme": 30.0,
    "reussite": 20.0,
    "gains": 15.0,
    "cote": 20.0,
    "aptitude": 15.0,
}
CLES_POIDS_ATTENDUES: frozenset[str] = frozenset(POIDS_PAR_DEFAUT.keys())

POINTS_PLACE: dict[int, float] = {
    1: 10.0, 2: 8.0, 3: 6.5, 4: 5.0, 5: 4.0,
    6: 3.0, 7: 2.0, 8: 1.5, 9: 1.0, 0: 0.5,
}
POIDS_RECENCE: list[float] = [1.0, 0.85, 0.70, 0.55, 0.40, 0.30, 0.25, 0.20]
NOTE_NEUTRE: float = 40.0

LETTRE_DISCIPLINE: dict[str, str] = {
    "attelé": "a", "attele": "a",
    "monté": "m", "monte": "m",
    "plat": "p",
    "haies": "h",
    "steeple": "s",
    "cross": "c",
}

# Caractères de résultat reconnus dans la musique :
#   0-9 : place (0 = au-delà de la 9e/10e place selon la source)
#   D   : disqualifié
#   T   : tombé
#   A   : arrêté
#   R   : rétrogradé
#   N   : non-partant / retiré
# Lettres minuscules : code de discipline (a, m, p, h, s, c).
# Les années entre parenthèses ex. (25) ou (2025) sont ignorées.
MOTIF_MUSIQUE = re.compile(r"(\d{1,2}|[DTARN])([a-z])")
MOTIF_ANNEES = re.compile(r"\(\d+\)")

COLONNES_DEFAUT: dict[str, Any] = {
    "num": None,
    "nom": "?",
    "jockey": "",
    "entraineur": "",
    "musique": "",
    "courses": None,
    "victoires": None,
    "places": None,
    "gains_carriere": None,
    "cote": None,
    "cote_ref": None,
    "non_partant": False,
    "avis": None,
    "d4": False,
    "oeilleres": False,
    "place_corde": None,
    "handicap_distance": None,
}

VALEURS_VRAIES = frozenset({"true", "1", "oui", "o", "yes", "y", "vrai"})
VALEURS_FAUSSES = frozenset({"false", "0", "non", "n", "no", "faux"})


# ---------------------------------------------------------------- conversions & validations

def convertir_booleen(valeur: Any, defaut: bool = False) -> bool:
    """Convertit explicitement un indicateur booléen (ex. non_partant).

    Reconnaît :
      - bool (True / False)
      - entiers / flottants 0 ou 1
      - chaînes : "True"/"False", "oui"/"non", "1"/"0", "yes"/"no", "vrai"/"faux"
      - valeurs manquantes (None, NaN, "") -> retourne `defaut`

    Toute autre valeur est journalisée en avertissement et retourne `defaut`.
    """
    if valeur is None:
        return defaut
    if isinstance(valeur, (bool, np.bool_)):
        return bool(valeur)
    if isinstance(valeur, (int, float, np.number)):
        if math.isnan(float(valeur)):
            return defaut
        if valeur == 1:
            return True
        if valeur == 0:
            return False
        logger.warning("Valeur booléenne numérique inconnue (%r) ; valeur par défaut %s utilisée.", valeur, defaut)
        return defaut
    if isinstance(valeur, str):
        texte = valeur.strip().lower()
        if texte == "":
            return defaut
        if texte in VALEURS_VRAIES:
            return True
        if texte in VALEURS_FAUSSES:
            return False
        logger.warning("Chaîne booléenne inconnue (%r) ; valeur par défaut %s utilisée.", valeur, defaut)
        return defaut

    logger.warning("Type booléen inattendu (%r) ; valeur par défaut %s utilisée.", valeur, defaut)
    return defaut


def valider_poids(poids: dict[str, Any] | None) -> dict[str, float]:
    """Valide le dictionnaire des poids de notation.

    Lève ValueError si :
      - des clés obligatoires manquent ou des clés inconnues sont présentes ;
      - un poids est non numérique, NaN, infini ou négatif ;
      - la somme totale des poids est nulle.
    """
    if poids is None:
        return dict(POIDS_PAR_DEFAUT)
    if not isinstance(poids, dict):
        raise ValueError("Les poids doivent être fournis sous forme de dictionnaire.")

    cles = set(poids.keys())
    inconnues = cles - CLES_POIDS_ATTENDUES
    manquantes = CLES_POIDS_ATTENDUES - cles
    if inconnues:
        raise ValueError(f"Clé(s) de poids inconnue(s) : {sorted(inconnues)}.")
    if manquantes:
        raise ValueError(f"Clé(s) de poids manquante(s) : {sorted(manquantes)}.")

    propres: dict[str, float] = {}
    for cle, val in poids.items():
        if isinstance(val, bool) or not isinstance(val, (int, float, np.number)):
            raise ValueError(f"Le poids '{cle}' doit être un nombre réel (reçu : {val!r}).")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"Le poids '{cle}' doit être fini (reçu : {val!r}).")
        if fval < 0:
            raise ValueError(f"Le poids '{cle}' ne peut pas être négatif (reçu : {val!r}).")
        propres[cle] = fval

    if sum(propres.values()) <= 0:
        raise ValueError("La somme des poids doit être strictement positive.")
    return propres


def _est_nombre_fini(val: Any) -> bool:
    if val is None or isinstance(val, bool):
        return False
    try:
        return math.isfinite(float(val))
    except (TypeError, ValueError):
        return False


def valider_statistiques_partant(row: pd.Series | dict[str, Any]) -> list[str]:
    """Vérifie la cohérence des statistiques de carrière d'un partant.

    Ne modifie jamais les données silencieusement : renvoie la liste des anomalies.
    """
    anomalies: list[str] = []
    nom = row.get("nom", "?")
    num = row.get("num", "?")
    prefixe = f"Partant N°{num} ({nom})"

    champs_non_neg = ("courses", "victoires", "places", "gains_carriere")
    valeurs: dict[str, float | None] = {}
    for champ in champs_non_neg:
        brut = row.get(champ)
        if brut is None or (isinstance(brut, str) and brut.strip() == ""):
            valeurs[champ] = None
            continue
        if isinstance(brut, float) and math.isnan(brut):
            valeurs[champ] = None
            continue
        if not _est_nombre_fini(brut):
            anomalies.append(f"{prefixe} : '{champ}' non numérique ou non fini ({brut!r}).")
            valeurs[champ] = None
            continue
        fval = float(brut)
        if fval < 0:
            anomalies.append(f"{prefixe} : '{champ}' négatif ({fval}).")
        valeurs[champ] = fval

    c, v, p = valeurs["courses"], valeurs["victoires"], valeurs["places"]
    if c is not None and v is not None and v > c:
        anomalies.append(f"{prefixe} : victoires ({v}) supérieures au nombre de courses ({c}).")
    if c is not None and p is not None and p > c:
        anomalies.append(f"{prefixe} : places ({p}) supérieures au nombre de courses ({c}).")
    if c is not None and v is not None and p is not None and (v + p) > (2 * c):
        anomalies.append(f"{prefixe} : incohérence entre victoires ({v}), places ({p}) et courses ({c}).")

    return anomalies


# ---------------------------------------------------------------- musique

def lire_musique_detail(musique: Any) -> list[tuple[int | str, str]]:
    """Parse une chaîne de musique du plus récent au plus ancien.

    Exemple : '1a3pDa(25)0a' -> [(1, 'a'), (3, 'p'), ('D', 'a'), (0, 'a')].
    Les années entre parenthèses sont ignorées.
    Les segments inconnus sont ignorés et signalés via journalisation (debug/warning).
    """
    if musique is None or not isinstance(musique, str):
        return []
    texte = MOTIF_ANNEES.sub("", musique).strip()
    if not texte:
        return []

    tokens = MOTIF_MUSIQUE.findall(texte)
    residus = MOTIF_MUSIQUE.sub("", texte).strip()
    if residus:
        logger.warning("Caractères non reconnus dans la musique %r (ignorés : %r).", musique, residus)

    # 10e et au-delà = 0 (non placé), comme le PMU : « 11p » n'est pas une victoire
    return [((int(p) if int(p) < 10 else 0) if p.isdigit() else p, d) for p, d in tokens]


def lire_musique(musique: Any) -> list[int | str]:
    """Renvoie uniquement la liste des places / incidents issus de la musique."""
    return [p for p, _d in lire_musique_detail(musique)]


def _points(place: int | str) -> float:
    return POINTS_PLACE.get(place, 0.0) if isinstance(place, int) else 0.0


def note_forme(musique: Any, nb: int = 5) -> float | None:
    """Calcule la note de forme (0-100) sur les `nb` dernières sorties."""
    places = lire_musique(musique)[:nb]
    if not places:
        return None
    total = maxi = 0.0
    for i, place in enumerate(places):
        poids = POIDS_RECENCE[i] if i < len(POIDS_RECENCE) else POIDS_RECENCE[-1]
        total += poids * _points(place)
        maxi += poids * 10.0
    return round(100.0 * total / maxi, 1) if maxi > 0 else None


def analyser_aptitude(musique: Any, discipline: str | None, nb: int = 8) -> tuple[float | None, str]:
    """Analyse l'aptitude d'un cheval dans une discipline donnée.

    Retourne un couple (note, statut) où statut vaut :
      - 'connue'                 : au moins une sortie trouvée dans la discipline
      - 'aucune_donnee'          : aucune sortie récente dans la discipline ou musique vide
      - 'discipline_inconnue'    : discipline absente ou non reconnue
    """
    if not discipline or not str(discipline).strip():
        return None, "discipline_inconnue"
    lettre = LETTRE_DISCIPLINE.get(str(discipline).strip().lower())
    if not lettre:
        return None, "discipline_inconnue"

    detail = lire_musique_detail(musique)[:nb]
    if not detail:
        return None, "aucune_donnee"

    dans_disc = [(i, p) for i, (p, d) in enumerate(detail) if d == lettre]
    if not dans_disc:
        return None, "aucune_donnee"

    total = sum((POIDS_RECENCE[i] if i < len(POIDS_RECENCE) else POIDS_RECENCE[-1]) * _points(p) for i, p in dans_disc)
    maxi = sum((POIDS_RECENCE[i] if i < len(POIDS_RECENCE) else POIDS_RECENCE[-1]) * 10.0 for i, _p in dans_disc)
    return (round(100.0 * total / maxi, 1) if maxi > 0 else None), "connue"


def note_aptitude(musique: Any, discipline: str | None, nb: int = 8) -> float | None:
    """Renvoie la note d'aptitude (0-100) ou None si inconnue."""
    note, _statut = analyser_aptitude(musique, discipline, nb=nb)
    return note


# ---------------------------------------------------------------- réussite

def note_reussite(courses: Any, victoires: Any, places: Any) -> float | None:
    """Calcule un taux de réussite lissé (0-100) si les données sont cohérentes."""
    if not (_est_nombre_fini(courses) and _est_nombre_fini(victoires) and _est_nombre_fini(places)):
        return None
    c, v, p = float(courses), float(victoires), float(places)
    if c <= 0 or v < 0 or p < 0 or v > c or p > c:
        return None
    k = 5.0
    taux_v = (v + k * 0.10) / (c + k)
    taux_p = (p + k * 0.35) / (c + k)
    note = 100.0 * (0.5 * min(taux_v / 0.35, 1.0) + 0.5 * min(taux_p / 0.75, 1.0))
    return round(note, 1)


# ---------------------------------------------------------------- utilitaires

def _rang_en_note(serie: pd.Series) -> pd.Series:
    valides = serie.dropna()
    if len(valides) <= 1:
        return serie.where(serie.isna(), 100.0)
    return (valides.rank(method="average") - 1) / (len(valides) - 1) * 100.0


def _prob_implicite_en_note(cote: pd.Series) -> pd.Series:
    """Convertit 1/cote en note 0-100 en préservant les écarts relatifs."""
    inv = 1.0 / cote.where(cote > 1.0)
    valides = inv.dropna()
    if len(valides) <= 1:
        return pd.Series(np.nan, index=cote.index, dtype=float)
    maxi = valides.max()
    return (inv / maxi * 100.0).clip(0.0, 100.0)


NOMS_FORTS: dict[str, str] = {
    "n_forme": "en forme",
    "n_reussite": "régulier",
    "n_gains": "gains élevés",
    "n_cote": "cote basse (marché)",
    "n_aptitude": "références dans la discipline",
}
NOMS_FAIBLES: dict[str, str] = {
    "n_forme": "forme récente faible",
    "n_reussite": "irrégulier",
    "n_gains": "gains modestes",
    "n_cote": "cote élevée (marché)",
    "n_aptitude": "références faibles dans la discipline",
}


def _explication(ligne: pd.Series) -> str:
    """Génère une explication descriptive basée uniquement sur les colonnes disponibles."""
    forts: list[str] = []
    faibles: list[str] = []
    for col, label in NOMS_FORTS.items():
        if col in ligne.index and pd.notna(ligne[col]) and _est_nombre_fini(ligne[col]):
            val = float(ligne[col])
            if val >= 70.0:
                forts.append(label)
            elif val <= 25.0:
                faibles.append(NOMS_FAIBLES[col])

    if not forts and not faibles:
        disponibles = any(
            col in ligne.index and pd.notna(ligne[col]) and _est_nombre_fini(ligne[col])
            for col in NOMS_FORTS
        )
        return "profil moyen" if disponibles else "données insuffisantes"
    if forts and faibles:
        return ", ".join(forts) + " · points de vigilance : " + ", ".join(faibles)
    if faibles:
        return "points de vigilance : " + ", ".join(faibles)
    return ", ".join(forts)


# ---------------------------------------------------------------- calcul principal

def calculer(
    partants: list[dict[str, Any]],
    poids: dict[str, float] | None = None,
    discipline: str | None = None,
) -> pd.DataFrame:
    """Calcule les notes descriptives sur 100 pour chaque partant actif.

    Ne modifie pas les valeurs manquantes en mauvaises performances.
    Lève ValueError si les poids sont invalides.
    """
    poids_valides = valider_poids(poids)
    df = pd.DataFrame(partants)
    if df.empty:
        return df

    for col, defaut in COLONNES_DEFAUT.items():
        if col not in df.columns:
            df[col] = defaut

    df["non_partant"] = df["non_partant"].apply(convertir_booleen)
    df = df[~df["non_partant"]].copy()
    if df.empty:
        return df

    # Audit des statistiques (journalisé, sans correction silencieuse)
    anomalies_col: list[str] = []
    for _, row in df.iterrows():
        anoms = valider_statistiques_partant(row)
        if anoms:
            for a in anoms:
                logger.warning(a)
        anomalies_col.append("; ".join(anoms))
    df["anomalies_donnees"] = anomalies_col

    df["n_forme"] = df["musique"].apply(note_forme)
    df["n_reussite"] = df.apply(
        lambda r: note_reussite(r.get("courses"), r.get("victoires"), r.get("places")),
        axis=1,
    )

    aptitudes = df["musique"].apply(lambda m: analyser_aptitude(m, discipline))
    df["n_aptitude"] = [a[0] for a in aptitudes]
    df["statut_aptitude"] = [a[1] for a in aptitudes]

    courses_num = pd.to_numeric(df["courses"], errors="coerce")
    gains_num = pd.to_numeric(df["gains_carriere"], errors="coerce")
    gains_num = gains_num.where(np.isfinite(gains_num) & (gains_num >= 0))   # gains négatifs ou infinis : ignorés
    gains_par_course = gains_num / courses_num.where(courses_num > 0)
    df["n_gains"] = _rang_en_note(gains_par_course)

    cote_num = pd.to_numeric(df["cote"], errors="coerce")
    df["n_cote"] = _prob_implicite_en_note(cote_num)

    critere_vers_poids = {
        "n_forme": poids_valides["forme"],
        "n_reussite": poids_valides["reussite"],
        "n_gains": poids_valides["gains"],
        "n_cote": poids_valides["cote"],
        "n_aptitude": poids_valides["aptitude"],
    }

    # Moyenne pondérée sur les critères effectivement connus (évite de pénaliser les inconnus)
    scores: list[float] = []
    for _, row in df.iterrows():
        num_acc = 0.0
        den_acc = 0.0
        for col, w in critere_vers_poids.items():
            if w <= 0:
                continue
            val = row[col]
            if pd.notna(val) and _est_nombre_fini(val):
                num_acc += float(val) * w
                den_acc += w
        if den_acc > 0:
            scores.append(round(num_acc / den_acc, 1))
        else:
            scores.append(NOTE_NEUTRE)

    df["score"] = scores

    avis = pd.to_numeric(df["avis"], errors="coerce").clip(0, 10)
    df["score"] = (df["score"] + ((avis - 5.0) * 2.0).fillna(0.0)).clip(0.0, 100.0).round(1)

    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df.insert(0, "rang", range(1, len(df) + 1))
    df["pourquoi"] = df.apply(_explication, axis=1)
    return df


# ---------------------------------------------------------------- risque de faute

def taux_faute(musique: Any, nb: int = 10) -> float:
    """Part lissée des incidents (D, T, A, R, N) dans les `nb` dernières sorties."""
    places = lire_musique(musique)[:nb]
    k, base = 4.0, 0.04
    fautes = sum(1 for p in places if not isinstance(p, int))
    return round(min((fautes + k * base) / (len(places) + k), 0.45), 3)


# ---------------------------------------------------------------- v39 : régularité dans les places
REGULARITE_NB = 8          # on regarde les 8 dernières courses de la musique
REGULARITE_MIN_COURSES = 4  # en dessous, pas assez de courses pour juger


def regularite_places(musique: Any, nb: int = REGULARITE_NB) -> tuple[int, int] | None:
    """🎯 Combien de fois le cheval a fini 3e, 4e ou 5e sur ses `nb` dernières courses.
    Renvoie (nombre de 3e-5e, nombre de courses lues) ou None si moins de 4 courses.
    Une faute (D, A, T…) compte comme une course sans place."""
    places = lire_musique(musique)[:nb]
    if len(places) < REGULARITE_MIN_COURSES:
        return None
    dans_3_5 = sum(1 for p in places if isinstance(p, int) and 3 <= p <= 5)
    return dans_3_5, len(places)


# ---------------------------------------------------------------- v42 : cheval en progression
def _rang_musique(p: int | str) -> int:
    """Place lisible pour comparer : 1..9 tels quels, 0 (10e et plus) = 10, faute (D, A, T…) = 12."""
    if isinstance(p, int):
        return 10 if p == 0 else p
    return 12


def en_progression(musique: Any, nb: int = 5) -> list[int] | None:
    """📈 Le cheval progresse course après course, en partant de places moyennes ou mauvaises.
    Ex. « 5a 6a 7a 8a 0a » (la plus récente d'abord) : 10 → 8 → 7 → 6 → 5.
    Conditions : au moins 4 courses lues ; la dernière est une vraie place (pas une faute) et
    au plus 6e ; presque chaque course est meilleure que la précédente (au plus un faux pas) ;
    la dernière est nettement meilleure que la moyenne d'avant (d'au moins 2 places) ;
    avant, il était en moyenne 5e ou plus loin (sinon c'est un cheval déjà en forme, pas caché).
    Renvoie les places de la plus ancienne à la plus récente, ou None."""
    places = lire_musique(musique)[:nb]
    if len(places) < 4 or not isinstance(places[0], int) or places[0] == 0:
        return None
    rangs = [_rang_musique(p) for p in places]          # du plus récent au plus ancien
    recent, avant = rangs[0], rangs[1:]
    if recent > 6:
        return None
    moyenne_avant = sum(avant) / len(avant)
    if moyenne_avant < 5 or recent > moyenne_avant - 2:
        return None
    chrono = rangs[::-1]                                 # du plus ancien au plus récent
    reculs = sum(1 for a, b in zip(chrono, chrono[1:]) if b > a)
    if reculs > 1:
        return None
    return chrono
