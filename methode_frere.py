"""
© 2026 Coach Kamusona — Tous droits réservés.
Test de la méthode du grand frère :
  1) 8 chevaux choisis d'après leur musique ;
  2) filtre pair / impair sur ces 8 chevaux.
On compare trois façons de jouer, sur des courses déjà courues :
  A = les 8 de la musique + filtre pair / impair
  B = les 8 de la musique + filtre AU HASARD (même nombre de chevaux que A)
  C = les 8 de la musique, sans filtre
Si A ne fait pas mieux que B, le pair / impair n'apporte rien.
"""

import random
from math import comb

from scoring import note_forme

NB_SELECTION = 8
TIRAGES_HASARD = 300      # B est rejoué 300 fois par course pour une moyenne stable

REGLES = {
    "majoritaire": "Garder le groupe (pairs ou impairs) le plus nombreux parmi les 8",
    "pairs": "Garder seulement les numéros pairs",
    "impairs": "Garder seulement les numéros impairs",
}


def selection_musique(partants: list[dict], n: int = NB_SELECTION) -> list[int]:
    """Les n chevaux à la meilleure musique (8 dernières courses, la plus récente compte le plus)."""
    lignes = []
    for p in partants:
        if p.get("non_partant") or p.get("num") is None:
            continue
        note = note_forme(p.get("musique"), nb=8)
        lignes.append((-(note if note is not None else -1), int(float(p["num"]))))
    lignes.sort()
    return [num for _, num in lignes[:n]]


def filtre_parite(selection: list[int], regle: str = "majoritaire") -> list[int]:
    pairs = [n for n in selection if n % 2 == 0]
    impairs = [n for n in selection if n % 2 == 1]
    if regle == "pairs":
        return pairs
    if regle == "impairs":
        return impairs
    return pairs if len(pairs) >= len(impairs) else impairs


def resultat_jeu(chevaux: list[int], arrivee4: list[int]) -> dict:
    """2 sur 4 et Multi en 4 joués en combiné avec ces chevaux.
    mises = nombre de combinaisons (1 combinaison = 1 mise de base)."""
    k = len(chevaux)
    m = len(set(chevaux) & set(arrivee4))
    return {
        "k": k,
        "mises_2sur4": comb(k, 2),
        "gagnants_2sur4": comb(m, 2),          # chaque paire placée dans les 4 premiers paie
        "touche_2sur4": m >= 2,
        "mises_multi": comb(k, 4),
        "touche_multi": k >= 4 and m == 4,
    }


def tester_course(partants: list[dict], arrivee: list[int], regle: str = "majoritaire",
                  graine: int = 0) -> dict | None:
    """Résultat des trois méthodes pour une course."""
    arrivee4 = [int(n) for n in arrivee[:4]]
    sel8 = selection_musique(partants)
    if len(sel8) < NB_SELECTION or len(arrivee4) < 4:
        return None
    a = filtre_parite(sel8, regle)
    res = {"selection": sel8, "A_chevaux": a,
           "A": resultat_jeu(a, arrivee4), "C": resultat_jeu(sel8, arrivee4)}

    # B : même nombre de chevaux que A, mais tirés au hasard parmi les 8 (moyenne de 300 tirages)
    rng = random.Random(graine)
    cumul = {"k": len(a), "mises_2sur4": 0.0, "gagnants_2sur4": 0.0, "touche_2sur4": 0.0,
             "mises_multi": 0.0, "touche_multi": 0.0}
    for _ in range(TIRAGES_HASARD):
        r = resultat_jeu(rng.sample(sel8, len(a)), arrivee4)
        for cle in ("mises_2sur4", "gagnants_2sur4", "touche_2sur4", "mises_multi", "touche_multi"):
            cumul[cle] += float(r[cle]) / TIRAGES_HASARD
    res["B"] = cumul
    return res


def synthese(resultats: list[dict]) -> list[dict]:
    """Une ligne par méthode : % de courses touchées et efficacité par mise."""
    lignes = []
    noms = {"A": "A · musique + pair/impair", "B": "B · musique + hasard", "C": "C · musique seule (8)"}
    n = len(resultats)
    for cle in ("A", "B", "C"):
        rs = [r[cle] for r in resultats]
        mises24 = sum(r["mises_2sur4"] for r in rs)
        mises_m = sum(r["mises_multi"] for r in rs)
        lignes.append({
            "Méthode": noms[cle],
            "Chevaux joués (moy.)": sum(r["k"] for r in rs) / n,
            "2 sur 4 touché": 100 * sum(float(r["touche_2sur4"]) for r in rs) / n,
            "Mises 2 sur 4": mises24,
            "Combinaisons gagnantes / 100 mises": 100 * sum(r["gagnants_2sur4"] for r in rs) / mises24 if mises24 else 0,
            "Multi en 4 touché": 100 * sum(float(r["touche_multi"]) for r in rs) / n,
            "Mises Multi": mises_m,
        })
    return lignes
