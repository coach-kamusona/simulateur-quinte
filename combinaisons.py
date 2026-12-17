"""
© 2026 Coach Kamusona — Tous droits réservés.
Calculateur de champ réduit : nombre de combinaisons et coût d'un pari combiné,
avec ou sans base(s), en désordre (comme sur la borne PMU).
"""

from math import comb

# (nom, chevaux à trouver, mise de base par défaut en €) — mises modifiables dans l'appli
PARIS = {
    "Quinté+": (5, 2.0),
    "Quarté+": (4, 1.3),
    "Tiercé": (3, 1.0),
    "Trio": (3, 1.0),
    "Couplé": (2, 1.5),
    "2 sur 4": (2, 3.0),
    "Multi": (4, 3.0),
}


def nb_combinaisons(pari: str, bases: int, champ: int) -> int:
    """Combinaisons en désordre : C(champ, chevaux manquants) une fois les bases posées."""
    k = PARIS[pari][0]
    if bases >= k:
        return 1 if bases == k and champ == 0 else 0
    manque = k - bases
    return comb(champ, manque) if champ >= manque else 0


def nb_multi(chevaux: int) -> int:
    """Multi : en 4 = 1 combinaison, en 5 = 5, en 6 = 15, en 7 = 35 (toutes les façons d'avoir les 4 premiers)."""
    return comb(chevaux, 4) if 4 <= chevaux <= 7 else 0
