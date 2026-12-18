"""
© 2026 Coach Kamusona — Tous droits réservés.
Consensus des pronostics : la méthode du grand frère.
On colle les pronostics de plusieurs sources, on compte les numéros qui reviennent,
on les classe, puis on croise avec l'avis du moteur Coach Kamusona.
"""

import re

import pandas as pd

NB_PLACES = 8          # un pronostic compte au plus 8 chevaux (comme la presse)
NUM_MAX = 30           # aucun départ au-delà de 30 partants


def lire_pronos(texte: str) -> list[tuple[str, list[int]]]:
    """Une ligne = un pronostic.  « ZEturf : 7 6 1 5 11 »  ou  « 7-6-1-5-11 »."""
    pronos, vues = [], set()
    for i, ligne in enumerate((texte or "").splitlines(), start=1):
        ligne = ligne.strip()
        if not ligne:
            continue
        if ":" in ligne:
            source, reste = ligne.split(":", 1)
        else:
            m = re.match(r"^\s*([^\d]*)(.*)$", ligne)
            source, reste = m.group(1), m.group(2)
        source = source.strip(" -–—=>\t") or f"Source {len(pronos) + 1}"
        nums = []
        for n in re.findall(r"\d+", reste):
            n = int(n)
            if 1 <= n <= NUM_MAX and n not in nums:
                nums.append(n)
        cle_source = re.sub(r"\s+", " ", source).strip().lower()
        if nums and not cle_source.startswith("source ") and cle_source in vues:
            continue                       # même source collée deux fois : comptée une seule fois
        if nums:
            vues.add(cle_source)
            pronos.append((source, nums[:NB_PLACES]))
    return pronos


def calculer_consensus(pronos: list[tuple[str, list[int]]]) -> pd.DataFrame:
    """Points façon « synthèse de la presse » : 1er = 8 pts, 2e = 7 pts … 8e = 1 pt."""
    lignes = {}
    for source, nums in pronos:
        for pos, n in enumerate(nums):
            l = lignes.setdefault(n, {"num": n, "citations": 0, "points": 0, "en_tete": 0, "sources": []})
            l["citations"] += 1
            l["points"] += NB_PLACES - pos
            l["en_tete"] += pos == 0
            l["sources"].append(f"{source} ({pos + 1}e)")
    if not lignes:
        return pd.DataFrame(columns=["num", "citations", "points", "en_tete", "sources"])
    df = pd.DataFrame(lignes.values())
    df["sources"] = df["sources"].map(" · ".join)
    return df.sort_values(["points", "citations", "en_tete"], ascending=False).reset_index(drop=True)


def croiser(cons: pd.DataFrame, sim: pd.DataFrame | None, nb_sources: int, poids_moteur: float) -> pd.DataFrame:
    """Classement final = (1 − poids) × consensus + poids × moteur, plus des étiquettes."""
    df = cons.copy()
    df["n_consensus"] = 100 * df["points"] / (NB_PLACES * max(nb_sources, 1))
    df["nom"], df["cote"], df["p_top5"], df["rang_moteur"] = None, None, None, None

    if sim is not None and not sim.empty:
        m = sim[["num", "nom", "cote", "p_top5"]].copy()
        m["num"] = pd.to_numeric(m["num"], errors="coerce").astype("Int64")
        m = m.dropna(subset=["num"]).sort_values("p_top5", ascending=False)
        m["rang_moteur"] = range(1, len(m) + 1)
        df = df.drop(columns=["nom", "cote", "p_top5", "rang_moteur"])
        df["num"] = df["num"].astype("Int64")
        df = m.merge(df, on="num", how="outer")           # garde les cités par personne ET les numéros inconnus
        df["p_top5"] = df["p_top5"].fillna(0)
        for c in ["citations", "points", "en_tete", "n_consensus"]:
            df[c] = df[c].fillna(0)
        df["sources"] = df["sources"].fillna("")
        df["n_moteur"] = 100 * df["p_top5"] / max(float(df["p_top5"].max()), 1e-9)
        df["note_finale"] = (1 - poids_moteur) * df["n_consensus"] + poids_moteur * df["n_moteur"]
    else:
        df["n_moteur"] = None
        df["note_finale"] = df["n_consensus"]

    def etiquette(r):
        part = r["citations"] / max(nb_sources, 1)
        moteur = r["rang_moteur"]
        if pd.notna(moteur) and moteur <= 3 and part >= 0.6:
            return "✅ Tout le monde d'accord"
        if pd.notna(moteur) and moteur <= 5 and part <= 0.25:
            return "🎯 Oublié par les experts"
        if pd.notna(moteur) and moteur > 8 and part >= 0.5:
            return "⚠️ Le moteur s'en méfie"
        if part >= 0.7:
            return "📰 Consensus fort"
        return ""

    df["etiquette"] = df.apply(etiquette, axis=1)
    df = df.sort_values(["note_finale", "citations"], ascending=False).reset_index(drop=True)
    df["rang"] = range(1, len(df) + 1)
    return df
