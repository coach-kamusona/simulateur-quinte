"""© 2026 Coach Kamusona — Tests du 🔎 radar outsiders (v38)."""
import pandas as pd

from consensus import calculer_consensus, course_avec_excuse, radar_outsiders


def _p(num, cote=None, musique="5a5a5a5a", np=False):
    return {"num": num, "nom": f"Cheval {num}", "cote": cote, "cote_ref": None, "musique": musique, "non_partant": np}


PRONOS = [("A", [1, 2, 3, 4, 5, 6, 7, 8]), ("B", [2, 1, 3, 4, 5, 6, 7, 8])]


def test_excuse():
    assert course_avec_excuse("Da1a3a8a")
    assert course_avec_excuse("0a2a4a(25)9a")
    assert not course_avec_excuse("Da8a9a7a")      # pas assez de bonnes courses avant
    assert not course_avec_excuse("1a2a3a")        # dernière course réussie


def test_radar_marche_et_exclusions():
    partants = [_p(n, cote=float(n + 2)) for n in range(1, 9)]
    partants += [_p(9, cote=3.5), _p(10, cote=80.0, musique="Da1a2a6a"), _p(11, cote=50.0), _p(12, cote=2.0, np=True)]
    r = radar_outsiders(calculer_consensus(PRONOS), partants)
    nums = list(r["num"])
    assert 9 in nums                                # 2e cote mais pas cité : 💸
    assert 10 in nums                               # course avec excuse : 🔁
    assert 11 not in nums                           # aucun signe
    assert 12 not in nums                           # non-partant
    assert not set(nums) & set(range(1, 9))         # le top 8 de la presse est exclu
    assert nums[0] == 9                             # à nombre de signes égal, la plus petite cote d'abord


def test_radar_moteur_et_vide():
    partants = [_p(n) for n in range(1, 11)]        # matin : aucune cote
    sim = pd.DataFrame({"num": list(range(1, 11)), "p_top5": [0.1] * 8 + [0.9, 0.05]})
    r = radar_outsiders(calculer_consensus(PRONOS), partants, sim)
    assert list(r["num"]) == [9]
    assert radar_outsiders(calculer_consensus(PRONOS), [], None).empty
