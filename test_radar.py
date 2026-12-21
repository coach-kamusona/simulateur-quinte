"""© 2026 Coach Kamusona — Tests du 🔎 radar outsiders (v38)."""
import pandas as pd

from consensus import calculer_consensus, course_avec_excuse, radar_outsiders


def _p(num, cote=None, musique="6a5a6a7a", np=False):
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


def test_regularite_places_v39():
    from scoring import regularite_places
    assert regularite_places("3a5a1aDa4a7a") == (3, 6)
    assert regularite_places("1a2a") is None                 # trop peu de courses
    assert regularite_places("(25)4a3a5a0a9a") == (3, 5)     # l'année est ignorée


def test_radar_souvent_place_v39():
    partants = [_p(n, cote=float(n + 2)) for n in range(1, 9)]
    partants += [_p(11, cote=50.0, musique="4a5a3a8a9a"), _p(12, cote=60.0)]
    r = radar_outsiders(calculer_consensus(PRONOS), partants)
    assert list(r["num"]) == [11]
    assert any("🎯" in s for s in r.loc[0, "signes"])


def test_mix_chasseur_regulier_v39():
    from simulation import signaux_arriere
    sim = pd.DataFrame({
        "num": [1, 2, 3, 4],
        "p_gagne": [.50, .20, .05, .05], "p_top2": [.7, .4, .1, .1], "p_top5": [.95, .9, .3, .3],
        "cote": [2.0, 4.0, 25.0, 30.0], "cote_ref": [2.0, 4.0, 25.0, 30.0],
        "musique": ["3a4a5a3a", "1a1a1a1a", "4a3a5a9a", "9a9a0a0a"],
    })
    out = signaux_arriere(sim)
    assert not out.loc[0, "chasseur_places"]     # favori, même s'il est souvent placé
    assert out.loc[2, "chasseur_places"]         # outsider souvent 3e-5e
    assert not out.loc[3, "chasseur_places"]


def test_tickets_caches_v40():
    from consensus import tickets_caches
    t = tickets_caches([12, 7, 15, 14, 3, 16, 11], [16, 11])
    assert t["Quinté+"] == [12, 7, 15, 16, 11]
    assert t["Quarté+"] == [12, 7, 16, 11]
    assert t["Tiercé"] == [12, 7, 16]
    assert tickets_caches([12, 7, 15], []) == {}
    t1 = tickets_caches([12, 7, 15, 14, 3], [18])          # un seul cheval caché
    assert t1["Quinté+"] == [12, 7, 15, 14, 18] and t1["Quarté+"] == [12, 7, 15, 18]


def test_en_progression_v42():
    from scoring import en_progression
    assert en_progression("5a6a7a8a0a") == [10, 8, 7, 6, 5]   # l'exemple : 0 → 8 → 7 → 6 → 5
    assert en_progression("3a7a5a9a0a") == [10, 9, 5, 7, 3]   # un seul faux pas accepté
    assert en_progression("1a1a2a1a3a") is None               # déjà en forme : pas caché
    assert en_progression("Da6a7a8a") is None                 # dernière course = faute
    assert en_progression("8a6a5a4a") is None                 # il recule
    assert en_progression("4a9a") is None                     # trop peu de courses
    assert en_progression("2a9a3a8a2a") is None               # en dents de scie


def test_radar_progression_v42():
    partants = [_p(n, cote=float(n + 2)) for n in range(1, 9)]
    partants += [_p(11, cote=45.0, musique="5a6a7a8a0a")]
    r = radar_outsiders(calculer_consensus(PRONOS), partants)
    assert list(r["num"]) == [11]
    assert any(s.startswith("📈") for s in r.loc[0, "signes"])


def test_methode_gaby_v47():
    from consensus import lire_pronos, lire_ref_gaby, methode_gaby, tickets_caches, COMPO_GABY
    partants = [_p(n, cote=float(n + 2)) for n in range(1, 9)]           # le top 8 de la presse
    partants += [_p(9, cote=11.0), _p(10, cote=18.0), _p(11, cote=39.0), _p(12, cote=17.0), _p(13, cote=25.0)]
    # sans liste Equidia : hors du top 8 de la presse
    g, origine = methode_gaby(None, calculer_consensus(PRONOS), partants)
    assert list(g["num"]) == [9, 12, 10] and "presse" in origine          # 3 plus petites cotes, 39 écarté
    # avec la ligne « Gaby: » : référence seulement, pas comptée dans le consensus
    texte = "Gaby: 1 2 3 4 9 12 10 13\nZEturf : 1 2 3"
    assert all(src.lower() != "gaby" for src, _ in lire_pronos(texte))
    g2, _o = methode_gaby(lire_ref_gaby(texte), None, partants)
    assert list(g2["num"]) == [5, 6, 7]                                  # non cités, plus petites cotes
    assert tickets_caches([1, 2, 3, 4], [5, 6, 7], COMPO_GABY)["Quinté+"] == [1, 2, 5, 6, 7]
    # le radar n'a plus de signe 👴 (méthode à part)
    r = radar_outsiders(calculer_consensus(PRONOS), partants)
    assert not any(x.startswith("👴") for signes in r["signes"] for x in signes)
