"""
© 2026 Coach Kamusona — Tous droits réservés.
Simulation probabiliste : la course est rejouée 10 000 fois (Plackett-Luce via Gumbel).

1. Le score technique (0-100) devient une probabilité de victoire (softmax).
2. Elle peut être mélangée avec la probabilité tirée de la cote (l'avis des parieurs).
   Avec poids_marche = 0, le calcul n'utilise jamais les colonnes cote et cote_ref.
3. Chaque simulation tire un ordre d'arrivée ; un cheval peut être éliminé selon
   son risque de faute, et il est alors classé hors des places.
4. On compte : % de victoires, % dans les 2, 3, 4 et 5 premiers (chaque pari utilise la bonne probabilité).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from scoring import en_progression, regularite_places, taux_faute

N_SIMULATIONS: int = 10_000
TEMPERATURE: float = 15.0  # 15 points d'écart de note = chances environ 2,7 fois plus grandes


def _normaliser(x: np.ndarray) -> np.ndarray:
    if not np.all(np.isfinite(x)):
        raise ValueError("Le vecteur de probabilités contient des valeurs non finies.")
    x = np.clip(x, 1e-12, None)
    total = float(x.sum())
    if total <= 0 or not math.isfinite(total):
        raise ValueError("Impossible de normaliser le vecteur de probabilités.")
    return x / total


def probabilites(df: pd.DataFrame, poids_marche: float = 0.5,
                 temperature: float | None = None) -> np.ndarray:
    """Probabilité de victoire de chaque cheval (somme = 1).

    poids_marche = 0 : modèle seul, les cotes ne sont pas lues.
    Les cotes manquantes (le matin, ou un cheval sans cote) ne bloquent jamais le calcul :
    ces chevaux reçoivent la plus petite probabilité du marché ; si aucune cote n'est
    connue, seul le modèle est utilisé.
    """
    if df.empty:
        return np.array([], dtype=float)

    temp = TEMPERATURE if temperature is None else float(temperature)
    if not math.isfinite(temp) or temp <= 0:
        raise ValueError(f"La température doit être strictement positive et finie (reçu : {temp!r}).")
    if isinstance(poids_marche, bool) or not isinstance(poids_marche, (int, float, np.number)):
        raise ValueError(f"poids_marche doit être un nombre (reçu : {poids_marche!r}).")
    pm = float(poids_marche)
    if not math.isfinite(pm) or not (0.0 <= pm <= 1.0):
        raise ValueError(f"poids_marche doit être compris entre 0 et 1 (reçu : {pm!r}).")
    if "score" not in df.columns:
        raise ValueError("La colonne 'score' est obligatoire.")

    scores = pd.to_numeric(df["score"], errors="coerce").to_numpy(dtype=float)
    if not np.all(np.isfinite(scores)):
        raise ValueError("La colonne 'score' contient des valeurs manquantes ou non finies.")
    p_modele = _normaliser(np.exp((scores - scores.max()) / temp))
    if pm == 0.0 or "cote" not in df.columns:
        return p_modele

    cotes = pd.to_numeric(df["cote"], errors="coerce").to_numpy(dtype=float)
    valides = np.isfinite(cotes) & (cotes > 1.0)
    if not valides.any():
        return p_modele
    inv = np.where(valides, 1.0 / np.where(valides, cotes, 2.0), np.nan)
    inv = np.where(np.isnan(inv), np.nanmin(inv), inv)
    p_marche = _normaliser(inv)
    # Mélange en « log » (comme Benter) : P ∝ P_modèle^(1-a) × P_marché^a
    return _normaliser(np.exp((1.0 - pm) * np.log(p_modele) + pm * np.log(p_marche)))


def calculer_rangs_apres_elimination(cles: np.ndarray, elimine: np.ndarray) -> np.ndarray:
    """Rangs (0 = 1er) parmi les chevaux non éliminés ; un cheval éliminé reçoit -1."""
    n_sim, nb = cles.shape
    cles_actives = np.where(elimine, -np.inf, cles)
    ordre = np.argsort(-cles_actives, axis=1)
    rangs = np.full((n_sim, nb), -1, dtype=int)
    rangs[np.arange(n_sim)[:, None], ordre] = np.arange(nb)[None, :]
    return np.where(elimine, -1, rangs)


def simuler(df: pd.DataFrame, poids_marche: float = 0.5, n: int = N_SIMULATIONS,
            graine: int = 42, temperature: float | None = None) -> pd.DataFrame:
    """Ajoute p_gagne, p_top2, p_top3, p_top4, p_top5, risque_faute, value et profil au tableau."""
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or int(n) <= 0:
        raise ValueError(f"Le nombre de simulations n doit être un entier positif (reçu : {n!r}).")
    n_sim = int(n)
    out = df.copy()
    if out.empty:
        return out

    p_win = probabilites(out, poids_marche=poids_marche, temperature=temperature)
    if "musique" in out.columns:
        faute = out["musique"].apply(taux_faute).to_numpy(dtype=float)
    else:
        faute = np.zeros(len(out), dtype=float)

    rng = np.random.default_rng(graine)
    nb = len(out)
    cles = np.log(p_win)[None, :] + rng.gumbel(size=(n_sim, nb))
    elimine = rng.random((n_sim, nb)) < faute[None, :]
    rangs = calculer_rangs_apres_elimination(cles, elimine)

    valides = np.any(rangs >= 0, axis=1)      # au moins un cheval classé dans la simulation
    nb_valides = int(valides.sum())
    if nb_valides == 0:
        out["p_gagne"] = out["p_top2"] = out["p_top3"] = out["p_top4"] = out["p_top5"] = 0.0
        out["statut_simulation"] = "sans_classement_valide"
    else:
        r = rangs[valides]
        out["p_gagne"] = (r == 0).sum(axis=0) / nb_valides
        out["p_top2"] = ((r >= 0) & (r < 2)).sum(axis=0) / nb_valides
        out["p_top3"] = ((r >= 0) & (r < 3)).sum(axis=0) / nb_valides
        out["p_top4"] = ((r >= 0) & (r < 4)).sum(axis=0) / nb_valides
        out["p_top5"] = ((r >= 0) & (r < 5)).sum(axis=0) / nb_valides
        out["statut_simulation"] = "valide"
    out["risque_faute"] = faute
    out["simulations_valides"] = nb_valides

    cote = pd.to_numeric(out["cote"], errors="coerce") if "cote" in out.columns else pd.Series(np.nan, index=out.index)
    out["value"] = (out["p_gagne"] * cote - 1).round(2)

    def profil(ligne: pd.Series) -> str:
        if ligne["statut_simulation"] != "valide":
            return ""
        if ligne["p_top3"] >= 0.55 and ligne["risque_faute"] < 0.12:
            return "Base solide"
        c = pd.to_numeric(ligne.get("cote"), errors="coerce")
        if ligne["p_top5"] >= 0.35 and pd.notna(c) and float(c) >= 15:
            return "Outsider prometteur"
        if ligne["risque_faute"] >= 0.25:
            return "Risque de faute"
        return ""

    out["profil"] = out.apply(profil, axis=1)
    return out


def signaux(r: pd.Series, discipline: str = "") -> list[str]:
    """Signaux lisibles, affichés sous forme de badges."""
    s: list[str] = []
    disc = str(discipline or "").lower()
    trot = disc in ("attelé", "attele", "monté", "monte")
    if r.get("d4") and trot:
        s.append("Déferré des 4")
    if r.get("oeilleres") and not trot:
        s.append("Œillères")
    if r.get("driver_change"):
        s.append("Changement de pilote")
    if r.get("inedit"):
        s.append("Inédit")
    try:
        ref, live = float(r.get("cote_ref")), float(r.get("cote"))
        if ref > 0 and live > 0:
            if ref / live >= 1.4:
                s.append("Très joué")
            elif ref / live <= 0.7:
                s.append("Délaissé")
    except (TypeError, ValueError):
        pass
    return s


def _col(df: pd.DataFrame, nom: str) -> pd.Series:
    """Colonne numérique sûre : NaN si elle n'existe pas."""
    if nom in df.columns:
        return pd.to_numeric(df[nom], errors="coerce").replace([np.inf, -np.inf], np.nan)
    return pd.Series(np.nan, index=df.index, dtype=float)


def signaux_arriere(sim: pd.DataFrame, baisse_min: float = 0.20, cote_min: float = 8.0,
                    cote_ref_min: float = 6.0) -> pd.DataFrame:
    """v36 — repère les chevaux « de l'arrière » (3e à 5e) que le public néglige.
    • p_3_a_5 : chance de finir 3e, 4e ou 5e (= p_top5 − p_top2).
    • 🎯 chasseur de places : p_3_a_5 nettement au-dessus de la moyenne de la course
      (seuil relatif au nombre de partants) avec une cote > 8, OU (v39) au moins 3 fois 3e-5e
      sur ses 8 dernières courses ; dans les deux cas, pas un favori (chance de gagner sous la
      moyenne, cote pas sous 6).
    • 💸 cote en baisse : outsider du matin (cote de référence ≥ 6) dont la cote a baissé d'au moins 20 %.
    """
    if sim is None or sim.empty:
        return sim
    out = sim.copy()
    n = max(len(out), 1)
    p_top5, p_top2, p_gagne = _col(out, "p_top5"), _col(out, "p_top2"), _col(out, "p_gagne")
    cote, cote_ref = _col(out, "cote"), _col(out, "cote_ref")
    out["p_3_a_5"] = (p_top5 - p_top2).clip(lower=0.0)
    moyenne_3_5 = min(3, max(n - 2, 0)) / n          # chance « moyenne » d'être 3e-5e dans cette course
    # v39 : régularité 3e-5e lue dans la musique (ex. 3 fois sur 8)
    if "musique" in out.columns:
        reg = out["musique"].map(regularite_places)
    else:
        reg = pd.Series([None] * len(out), index=out.index)
    out["places_3_5"] = reg.map(lambda r: r[0] if r else np.nan)
    out["courses_lues"] = reg.map(lambda r: r[1] if r else np.nan)
    out["regulier_places"] = (out["places_3_5"] >= 3).fillna(False).astype(bool)
    pas_favori = (p_gagne <= 1.0 / n) & ~(cote < 6)          # cote inconnue : on ne l'exclut pas
    # v42 : 📈 en progression (ex. 0a 8a 7a 6a 5a), jamais un favori
    if "musique" in out.columns:
        prog = out["musique"].map(en_progression)
    else:
        prog = pd.Series([None] * len(out), index=out.index)
    out["progression"] = prog.map(lambda c: "-".join("0" if x >= 10 else str(x) for x in c) if c else "")
    out["en_progression"] = (prog.notna() & pas_favori).fillna(False).astype(bool)
    out["chasseur_places"] = ((((out["p_3_a_5"] >= 1.25 * moyenne_3_5) & (cote > cote_min))
                               | out["regulier_places"]) & pas_favori).fillna(False).astype(bool)
    valide = (cote_ref > 1) & (cote > 1)
    out["variation_cote"] = ((cote - cote_ref) / cote_ref).where(valide)
    out["cote_en_baisse"] = (valide & (cote_ref >= cote_ref_min)
                             & (out["variation_cote"] <= -abs(baisse_min))).fillna(False).astype(bool)
    return out
