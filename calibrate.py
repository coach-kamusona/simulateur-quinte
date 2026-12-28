"""
© 2026 Coach Kamusona — Tous droits réservés.
Calibration des poids du moteur à partir des courses collectées dans data/.

Lancement : python calibrate.py  (ou via GitHub Actions, voir README).
Garanties :
  - Séparation chronologique stricte : apprentissage / validation / test.
  - Indépendance totale des colonnes `cote` et `cote_ref`.
  - Rapport détaillé des lignes/courses rejetées et des raisons.
  - Vérification stricte de la convergence de l'optimiseur scipy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from scoring import calculer

DATA_DIR = Path(__file__).parent / "data"
COLONNES_OBLIGATOIRES = frozenset({"date", "reunion", "course", "discipline", "arrivee", "num"})


@dataclass
class RapportChargement:
    courses: list[tuple[str, list[dict[str, Any]], int, str]] = field(default_factory=list)
    nb_courses_lues: int = 0
    nb_courses_rejetees: int = 0
    raisons_rejet: dict[str, int] = field(default_factory=dict)

    def rejeter(self, raison: str) -> None:
        self.nb_courses_rejetees += 1
        self.raisons_rejet[raison] = self.raisons_rejet.get(raison, 0) + 1


def _capture_avant_depart(ligne: pd.Series) -> bool:
    """Vrai si la capture du matin a été faite avant l'heure de départ prévue."""
    try:
        capture = pd.Timestamp(ligne["horodatage"])
        h, m = str(ligne["heure_depart"]).split(":")[:2]
        depart = capture.replace(hour=int(h), minute=int(m), second=0)
        return capture < depart
    except (KeyError, ValueError, TypeError, AttributeError):
        return False


def charger_courses_historiques(data_dir: Path = DATA_DIR, exiger_horodatage: bool = True) -> RapportChargement:
    """Charge les partants AVANT course (fichiers *_matin.csv) et l'arrivée officielle (*_soir.csv).

    Seules les captures du matin horodatées avant le départ sont gardées : les données connues
    après la course (cote finale, statistiques mises à jour) ne doivent pas servir à valider le moteur.
    """
    rapport = RapportChargement()
    fichiers = sorted(data_dir.glob("*_matin.csv"))
    if not fichiers:
        return rapport

    # arrivées officielles du soir, séparées
    arrivees: dict[tuple, str] = {}
    for f in sorted(data_dir.glob("*_soir.csv")):
        try:
            soir = pd.read_csv(f)
        except Exception:  # noqa: BLE001 — fichier illisible
            continue
        if not {"date", "reunion", "course", "arrivee"} <= set(soir.columns):
            continue
        for (d, r, c), g in soir.groupby(["date", "reunion", "course"]):
            arrivees[(str(d), int(r), int(c))] = g["arrivee"].iloc[0]

    frames: list[pd.DataFrame] = []
    for f in fichiers:
        df = pd.read_csv(f)
        manquantes = (COLONNES_OBLIGATOIRES - {"arrivee"}) - set(df.columns)
        if manquantes:
            rapport.rejeter(f"Colonnes obligatoires manquantes : {sorted(manquantes)}")
            continue
        if exiger_horodatage:
            if not {"horodatage", "heure_depart"} <= set(df.columns):
                rapport.rejeter("Archive ancienne non horodatée (ignorée pour la validation)")
                continue
            df = df[df.apply(_capture_avant_depart, axis=1)]
        df = df.copy()
        df["arrivee"] = [arrivees.get((str(d), int(r), int(c))) for d, r, c in
                         zip(df["date"], df["reunion"], df["course"])]
        frames.append(df)

    if not frames:
        return rapport

    df_all = pd.concat(frames, ignore_index=True)
    df_all["date_dt"] = pd.to_datetime(df_all["date"], errors="coerce")

    for (date_val, reunion, course), grp in df_all.groupby(["date", "reunion", "course"], dropna=False):
        rapport.nb_courses_lues += 1
        if pd.isna(grp["date_dt"].iloc[0]):
            rapport.rejeter("Date invalide")
            continue

        arr_brut = grp["arrivee"].iloc[0]
        if pd.isna(arr_brut) or str(arr_brut).strip() == "":
            rapport.rejeter("Arrivée manquante")
            continue

        gagnant_txt = str(arr_brut).split("-")[0].strip()
        if not gagnant_txt.isdigit():
            rapport.rejeter("Gagnant illisible")
            continue
        gagnant = int(gagnant_txt)

        if grp.duplicated(subset=["num"]).any():
            rapport.rejeter("Numéros de chevaux en doublon")
            continue

        nums_series = pd.to_numeric(grp["num"], errors="coerce")
        if nums_series.isna().any():
            rapport.rejeter("Numéro de cheval invalide")
            continue

        partants = grp.drop(columns=["date_dt"]).to_dict("records")
        nums_valides = {int(n) for n in nums_series.tolist()}
        if gagnant not in nums_valides:
            rapport.rejeter("Gagnant absent des partants")
            continue
        if len(nums_valides) < 4:
            rapport.rejeter("Moins de 4 partants")
            continue

        discipline = str(grp["discipline"].iloc[0] or "")
        date_iso = grp["date_dt"].iloc[0].strftime("%Y-%m-%d")
        rapport.courses.append((date_iso, partants, gagnant, discipline))

    # Tri chronologique strict
    rapport.courses.sort(key=lambda item: item[0])
    return rapport


def decouper_chronologique(
    courses: list[tuple[str, list[dict[str, Any]], int, str]],
    ratio_train: float = 0.6,
    ratio_val: float = 0.2,
) -> tuple[list, list, list]:
    """Découpe en apprentissage / validation / test par journées entières, dans l'ordre du temps."""
    # Découpage par JOURNÉES entières : une même journée n'est jamais coupée en deux
    courses = sorted(courses, key=lambda c: c[0])
    jours = sorted({c[0] for c in courses})
    n = len(jours)
    j_train = set(jours[:int(n * ratio_train)])
    j_val = set(jours[int(n * ratio_train):int(n * ratio_train) + int(n * ratio_val)])
    train = [c for c in courses if c[0] in j_train]
    val = [c for c in courses if c[0] in j_val]
    test = [c for c in courses if c[0] not in j_train and c[0] not in j_val]
    return train, val, test


CRITERES = ("n_forme", "n_reussite", "n_gains", "n_aptitude")
POIDS_NOTES = {"forme": 1.0, "reussite": 1.0, "gains": 1.0, "cote": 0.0, "aptitude": 1.0}


def preparer(courses: list[tuple[str, list[dict[str, Any]], int, str]]) -> list[tuple[np.ndarray, int]]:
    """Calcule une seule fois les notes de chaque critère (elles ne dépendent pas des poids).
    Renvoie, par course : (matrice chevaux × 4 critères avec NaN si inconnu, index du gagnant)."""
    prepa: list[tuple[np.ndarray, int]] = []
    for _date_iso, partants, gagnant, discipline in courses:
        res = calculer(partants, poids=POIDS_NOTES, discipline=discipline)
        if res.empty:
            continue
        nums = pd.to_numeric(res["num"], errors="coerce").to_numpy()
        idx = np.where(nums == gagnant)[0]
        if len(idx) == 0:
            continue
        notes = res[list(CRITERES)].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
        prepa.append((notes, int(idx[0])))
    return prepa


def perte_logloss(params: np.ndarray, courses: list) -> float:
    """Log-Loss moyenne du gagnant (plus petit = mieux), sans aucune donnée de cote.
    `courses` peut être la liste brute ou le résultat de preparer()."""
    if not courses:
        return float("nan")
    prepa = courses if isinstance(courses[0][0], np.ndarray) else preparer(courses)
    w_forme, w_reussite, w_gains, w_aptitude, temp = [float(x) for x in params]
    if not math.isfinite(temp) or temp <= 0:
        return 10.0
    w = np.array([max(w_forme, 0.0), max(w_reussite, 0.0), max(w_gains, 0.0), max(w_aptitude, 0.0)])
    if w.sum() <= 0:
        return 10.0

    pertes: list[float] = []
    for notes, gagnant in prepa:
        connus = np.isfinite(notes) & (w > 0)[None, :]
        num = np.where(connus, notes, 0.0) @ w
        den = connus.astype(float) @ w
        score = np.where(den > 0, num / np.where(den > 0, den, 1.0), 40.0)   # 40 = note neutre (comme scoring.py)
        z = (score - score.max()) / temp
        p = np.exp(z) / np.exp(z).sum()
        pertes.append(-math.log(float(np.clip(p[gagnant], 1e-6, 1.0))))
    return float(np.mean(pertes)) if pertes else float("nan")


def executer_calibration(
    courses: list[tuple[str, list[dict[str, Any]], int, str]],
    maxiter: int = 3000,
) -> dict[str, Any]:
    """Lance la calibration avec vérification stricte de l'optimiseur."""
    if len(courses) < 10:
        return {
            "succes": False,
            "message": f"Données insuffisantes ({len(courses)} courses ; minimum recommandé : 10 pour un test, 150+ pour une calibration).",
            "parametres": None,
        }

    lots = decouper_chronologique(courses)
    if not lots[0]:
        return {
            "succes": False,
            "message": "Échec : il faut au moins 2 journées distinctes pour séparer apprentissage et test.",
            "parametres": None,
        }
    train, val, test = (preparer(x) for x in lots)
    x0 = np.array([30.0, 20.0, 15.0, 15.0, 15.0], dtype=float)
    bornes = [(0.0, 100.0), (0.0, 100.0), (0.0, 100.0), (0.0, 100.0), (5.0, 40.0)]

    res = minimize(
        perte_logloss,
        x0,
        args=(train,),
        method="Nelder-Mead",
        bounds=bornes,
        options={"maxiter": maxiter},
    )

    if not res.success or not math.isfinite(float(res.fun)) or not np.all(np.isfinite(res.x)):
        return {
            "succes": False,
            "message": f"Échec de l'optimisation : {res.message}",
            "parametres": None,
            "loss_train": None,
            "loss_val": None,
            "loss_test": None,
        }

    # Vérifie le respect des bornes
    hors_bornes = any(
        not (lo <= val_x <= hi)
        for val_x, (lo, hi) in zip(res.x, bornes)
    )
    if hors_bornes:
        return {
            "succes": False,
            "message": "Paramètres optimisés hors bornes autorisées.",
            "parametres": None,
        }

    return {
        "succes": True,
        "message": str(res.message),
        "parametres": {
            "forme": float(res.x[0]),
            "reussite": float(res.x[1]),
            "gains": float(res.x[2]),
            "aptitude": float(res.x[3]),
            "temperature": float(res.x[4]),
        },
        "loss_train": perte_logloss(res.x, train),
        "loss_val": perte_logloss(res.x, val) if val else float("nan"),
        "loss_test": perte_logloss(res.x, test) if test else float("nan"),
        "periode": f"{courses[0][0]} -> {courses[-1][0]}",
        "reference_train": perte_logloss(np.array([30.0, 20.0, 15.0, 15.0, 15.0]), train),
        "reference_test": perte_logloss(np.array([30.0, 20.0, 15.0, 15.0, 15.0]), test) if test else float("nan"),
    }


def main() -> None:
    rapport = charger_courses_historiques()
    print(f"Courses lues     : {rapport.nb_courses_lues}")
    print(f"Courses rejetées : {rapport.nb_courses_rejetees}")
    print(f"Courses valides  : {len(rapport.courses)}")
    if rapport.raisons_rejet:
        print("Détail des rejets :")
        for raison, nb in rapport.raisons_rejet.items():
            print(f"  - {raison} : {nb}")

    resultat = executer_calibration(rapport.courses)
    if not resultat["succes"]:
        print(f"AVERTISSEMENT : {resultat['message']}")
        return

    print(f"Période couverte : {resultat['periode']}")
    print(f"Log-Loss train   : {resultat['loss_train']:.4f}")
    print(f"Log-Loss valid.  : {resultat['loss_val']:.4f}")
    print(f"Log-Loss test    : {resultat['loss_test']:.4f}")
    print(f"Paramètres       : {resultat['parametres']}")
    print(f"Réglage actuel   : Log-Loss test {resultat['reference_test']:.4f} (à comparer avec la ligne test ci-dessus)")
    print("Note : la Log-Loss d'apprentissage ne constitue pas une preuve de performance future.")


if __name__ == "__main__":
    main()
