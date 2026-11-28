"""
© 2026 Coach Kamusona — Tous droits réservés.
Simulation probabiliste : la course est rejouée 10 000 fois.

1. Le score technique (0-100) devient une probabilité de victoire (softmax).
2. Elle est mélangée avec la probabilité tirée de la cote (l'avis du marché).
3. Chaque simulation tire un ordre d'arrivée (modèle Plackett-Luce) ;
   un cheval peut être éliminé selon son risque de faute.
4. On compte : % de victoires, % dans les 3 premiers, % dans les 5 premiers.
"""

import numpy as np
import pandas as pd

from scoring import taux_faute

N_SIMULATIONS = 10_000
TEMPERATURE = 15.0  # 15 points de note d'écart = chances environ 2,7 fois plus grandes (à calibrer par le bilan)


def _normaliser(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 1e-9, None)
    return x / x.sum()


def probabilites(df: pd.DataFrame, poids_marche: float = 0.5) -> np.ndarray:
    """Probabilité de victoire de chaque cheval (somme = 1)."""
    p_modele = _normaliser(np.exp((df["score"].to_numpy(float) - df["score"].max()) / TEMPERATURE))
    cote = pd.to_numeric(df["cote"], errors="coerce").to_numpy(float)
    if poids_marche <= 0 or np.isnan(cote).all():
        return p_modele
    inv = np.where(np.isnan(cote) | (cote <= 1), np.nan, 1 / cote)
    inv = np.where(np.isnan(inv), np.nanmin(inv) if not np.isnan(inv).all() else 1.0, inv)
    p_marche = _normaliser(inv)
    # Mélange en "log" (comme Benter) : P ∝ P_modèle^(1-a) × P_marché^a
    return _normaliser(np.exp((1 - poids_marche) * np.log(p_modele) + poids_marche * np.log(p_marche)))


def simuler(df: pd.DataFrame, poids_marche: float = 0.5, n: int = N_SIMULATIONS,
            graine: int = 42) -> pd.DataFrame:
    """Ajoute p_gagne, p_top3, p_top5, risque_faute, value et profil au tableau."""
    df = df.copy()
    if df.empty:
        return df
    p_win = probabilites(df, poids_marche)
    faute = df["musique"].apply(taux_faute).to_numpy(float)
    rng = np.random.default_rng(graine)
    nb = len(df)

    # Plackett-Luce via l'astuce de Gumbel : trier log(p) + bruit de Gumbel
    cles = np.log(p_win)[None, :] + rng.gumbel(size=(n, nb))
    elimine = rng.random((n, nb)) < faute[None, :]
    cles = np.where(elimine, -np.inf, cles)
    ordre = np.argsort(-cles, axis=1)
    rang = np.empty_like(ordre)
    rang[np.arange(n)[:, None], ordre] = np.arange(nb)[None, :]
    rang = np.where(elimine, nb, rang)  # un cheval éliminé ne compte pas à l'arrivée

    df["p_gagne"] = (rang == 0).mean(axis=0)
    df["p_top3"] = (rang < 3).mean(axis=0)
    df["p_top5"] = (rang < 5).mean(axis=0)
    df["risque_faute"] = faute
    cote = pd.to_numeric(df["cote"], errors="coerce")
    df["value"] = (df["p_gagne"] * cote - 1).round(2)

    def profil(r) -> str:
        if r["p_top3"] >= 0.55 and r["risque_faute"] < 0.12:
            return "Base solide"
        if r["p_top5"] >= 0.35 and pd.notna(r["cote"]) and float(r["cote"]) >= 15:
            return "Outsider prometteur"
        if r["risque_faute"] >= 0.25:
            return "Risque de faute"
        return ""

    df["profil"] = df.apply(profil, axis=1)
    return df


def signaux(r: pd.Series, discipline: str = "") -> list[str]:
    """Signaux forts lisibles, à afficher sous forme de badges."""
    s = []
    disc = str(discipline or "").lower()
    if r.get("d4") and disc in ("attelé", "monté"):
        s.append("Déferré des 4")
    if r.get("oeilleres") and disc not in ("attelé", "monté"):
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
