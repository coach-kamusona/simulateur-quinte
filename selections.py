"""
© 2026 Coach Kamusona — Tous droits réservés.
Pour chaque course : favoris, outsiders et tocards, puis contrôle avec l'arrivée.
  Favoris   = les cotes les plus basses (ce que jouent les parieurs)
  Outsiders = cote entre COTE_OUTSIDER et COTE_TOCARD, classés par le moteur (chance de top 3)
  Tocards   = cote au-dessus de COTE_TOCARD, classés par le moteur (chance de top 3)
"""

import pandas as pd

COTE_OUTSIDER = 8.0
COTE_TOCARD = 30.0


def choisir(sim: pd.DataFrame, nb_fav: int = 3, nb_out: int = 3, nb_toc: int = 2) -> dict:
    """sim = tableau du moteur (colonnes num, cote, p_top3). Renvoie trois listes de numéros."""
    if sim is None or sim.empty:
        return {"favoris": [], "outsiders": [], "tocards": [], "sans_cote": True}
    df = sim.copy()
    df["num"] = pd.to_numeric(df["num"], errors="coerce")
    df = df.dropna(subset=["num"])
    df["num"] = df["num"].astype(int)
    df["cote"] = pd.to_numeric(df["cote"], errors="coerce")
    avec_cote = df.dropna(subset=["cote"])

    if len(avec_cote) < max(3, len(df) // 2):
        # pas encore de vraies cotes : on prend l'avis du moteur seul
        ordre = df.sort_values("p_top3", ascending=False)["num"].tolist()
        return {"favoris": ordre[:nb_fav], "outsiders": ordre[nb_fav:nb_fav + nb_out],
                "tocards": ordre[-nb_toc:] if nb_toc else [], "sans_cote": True}

    favoris = avec_cote.sort_values("cote")["num"].head(nb_fav).tolist()
    reste = avec_cote[~avec_cote["num"].isin(favoris)].sort_values("p_top3", ascending=False)
    outsiders = reste[(reste["cote"] >= COTE_OUTSIDER) & (reste["cote"] < COTE_TOCARD)]["num"].head(nb_out).tolist()
    tocards = reste[reste["cote"] >= COTE_TOCARD]["num"].head(nb_toc).tolist()
    return {"favoris": favoris, "outsiders": outsiders, "tocards": tocards, "sans_cote": False}


def controle(choix: dict, arrivee: list[int], places: int = 3) -> dict:
    """Combien de chevaux de chaque groupe ont fini dans les `places` premiers."""
    top = {int(n) for n in (arrivee or [])[:places]}
    return {g: [n for n in choix.get(g, []) if n in top] for g in ("favoris", "outsiders", "tocards")}


# ---------------------------------------------------------------- détail d'une course

INCIDENTS = {"TOMBE": "Tombé", "ARRETE": "Arrêté", "DISQUALIFIE": "Disqualifié",
             "NON_PARTANT": "Non-partant", "RESTE_AU_POTEAU": "Resté au poteau",
             "DEROBE": "Dérobé", "RETROGRADE": "Rétrogradé", "DESARCONNE": "Désarçonné"}


def statut_cheval(num: int, arrivee: list[int], partant: dict | None) -> str:
    """« 1er », « 7e », « Tombé », « Non-partant »… pour un numéro."""
    if partant:
        texte = (partant.get("incident") or "").upper()
        if partant.get("non_partant"):
            return "Non-partant"
        for cle, nom in INCIDENTS.items():
            if cle in texte:
                return nom
    if num in arrivee:
        rang = arrivee.index(num) + 1
        return "1er" if rang == 1 else f"{rang}e"
    if partant and partant.get("place"):
        try:
            rang = int(partant["place"])
            return "1er" if rang == 1 else f"{rang}e"
        except (TypeError, ValueError):
            pass
    return "Non placé" if partant or arrivee else "?"


def verifier_selection(nums: list[int], arrivee: list[int], partants: dict[int, dict]) -> dict:
    """Pour une sélection : chevaux dans l'arrivée, ordre / désordre, place de chacun."""
    k = len(nums)
    tete = arrivee[:k]
    dans = [n for n in nums if n in arrivee[:max(k, 3)]]
    if k and nums == tete:
        verdict = "✅ Dans l'ordre"
    elif k and set(nums) == set(tete):
        verdict = "✅ Désordre"
    elif k == 2 and set(nums) <= set(arrivee[:3]):
        verdict = "✅ Couplé placé (2 dans les 3)"
    else:
        verdict = f"{len(set(nums) & set(tete))} / {k} dans les {k} premiers"
    return {
        "dans_les_k": len(set(nums) & set(tete)),
        "dans_les_5": len(set(nums) & set(arrivee[:5])),
        "verdict": verdict,
        "places": " · ".join(f"{n} : {statut_cheval(n, arrivee, partants.get(n))}" for n in nums),
        "dans": dans,
    }
