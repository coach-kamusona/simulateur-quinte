import numpy as np
import pandas as pd
import pytest

import simulation


def _df_base():
    return pd.DataFrame([
        {"num": 1, "nom": "A", "score": 80.0, "musique": "1a2a", "cote": 3.0, "cote_ref": 4.0},
        {"num": 2, "nom": "B", "score": 60.0, "musique": "3a4a", "cote": 6.0, "cote_ref": 5.0},
        {"num": 3, "nom": "C", "score": 40.0, "musique": "5a6a", "cote": 15.0, "cote_ref": 12.0},
    ])


def test_rangs_apres_elimination():
    cles = np.array([[10.0, 8.0, 6.0]])
    elimine = np.array([[True, False, False]])
    rangs = simulation.calculer_rangs_apres_elimination(cles, elimine)
    assert rangs[0, 0] == -1
    assert rangs[0, 1] == 1 or rangs[0, 1] == 0  # cohérent avec la non-élimination
    assert rangs[0, 2] > rangs[0, 1]

    # Tous éliminés
    elimine_tous = np.array([[True, True, True]])
    rangs_tous = simulation.calculer_rangs_apres_elimination(cles, elimine_tous)
    assert np.all(rangs_tous == -1)


def test_tous_elimines_simuler():
    df = _df_base()
    df["musique"] = "DaDaDaDaDaDaDaDaDaDa"
    res = simulation.simuler(df, poids_marche=0.0, n=100, graine=1)
    assert "statut_simulation" in res.columns


def test_independance_sans_marche():
    df1 = _df_base()
    df2 = _df_base()
    df2["cote"] = [99.0, 1.5, 50.0]
    df2["cote_ref"] = [2.0, 40.0, 1.1]

    r1 = simulation.simuler(df1, poids_marche=0.0, n=500, graine=42)
    r2 = simulation.simuler(df2, poids_marche=0.0, n=500, graine=42)
    assert np.allclose(r1["p_gagne"], r2["p_gagne"])
    assert np.allclose(r1["p_top3"], r2["p_top3"])


def test_reproductibilite_graine_fixe():
    df = _df_base()
    r1 = simulation.simuler(df, poids_marche=0.0, n=500, graine=123)
    r2 = simulation.simuler(df, poids_marche=0.0, n=500, graine=123)
    assert np.allclose(r1["p_gagne"], r2["p_gagne"])


def test_validation_parametres():
    df = _df_base()
    with pytest.raises(ValueError):
        simulation.simuler(df, n=0)
    with pytest.raises(ValueError):
        simulation.simuler(df, poids_marche=1.5)
    with pytest.raises(ValueError):
        simulation.probabilites(df, temperature=0.0)
    df_nan = df.copy()
    df_nan.loc[0, "score"] = float("nan")
    with pytest.raises(ValueError):
        simulation.probabilites(df_nan, poids_marche=0.0)


def test_v30_top2_top4_coherents():
    """v30 : p_gagne <= p_top2 <= p_top3 <= p_top4 <= p_top5, et la somme des top 2 vaut 2."""
    import pandas as pd
    from simulation import simuler
    df = pd.DataFrame({"num": range(1, 9), "score": [80, 70, 65, 60, 50, 45, 40, 30],
                       "musique": ["1a2a"] * 8, "cote": [3, 5, 6, 8, 12, 15, 20, 40]})
    out = simuler(df, poids_marche=0.0, n=4000)
    for a, b in (("p_gagne", "p_top2"), ("p_top2", "p_top3"), ("p_top3", "p_top4"), ("p_top4", "p_top5")):
        assert (out[a] <= out[b] + 1e-9).all()
    assert abs(out["p_top2"].sum() - 2) < 0.05


def test_v30_consensus_source_en_double():
    from consensus import lire_pronos
    p = lire_pronos("Equidia : 1 2 3\nequidia : 4 5 6\nZEturf : 7 8")
    assert [s for s, _ in p] == ["Equidia", "ZEturf"]


def test_v30_calibration_par_journees():
    from calibrate import decouper_chronologique
    courses = [(f"2026-12-{j:02d}", [], 1, "") for j in range(1, 11) for _ in range(3)]
    train, val, test = decouper_chronologique(courses)
    jours = lambda x: {c[0] for c in x}
    assert not (jours(train) & jours(val)) and not (jours(val) & jours(test)) and not (jours(train) & jours(test))


def test_signaux_arriere_v36():
    import pandas as pd
    from simulation import signaux_arriere
    sim = pd.DataFrame({
        "num": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "p_gagne": [.35, .20, .05, .04, .10, .06, .05, .05, .05, .05],
        "p_top2": [.55, .40, .10, .08, .20, .10, .10, .10, .10, .07],
        "p_top5": [.90, .80, .55, .30, .60, .40, .35, .35, .40, .35],
        "cote": [2.0, 4.0, 15.0, 30.0, 6.0, 9.0, 12.0, 20.0, 25.0, 40.0],
        "cote_ref": [2.5, 4.0, 16.0, 45.0, 6.0, 9.0, 12.0, 20.0, 25.0, None],
    })
    out = signaux_arriere(sim)
    assert out.loc[2, "chasseur_places"]            # n°3 : p 3e-5e = 0.45, cote 15
    assert not out.loc[0, "chasseur_places"]        # le favori n'est pas un chasseur de places
    assert out.loc[3, "cote_en_baisse"]             # n°4 : 45 → 30 (−33 %)
    assert not out.loc[0, "cote_en_baisse"]         # favori 2.5 → 2.0 : ignoré (pas un outsider)
    assert not out.loc[9, "cote_en_baisse"]         # pas de cote de référence
    assert signaux_arriere(pd.DataFrame()).empty
    assert "p_3_a_5" in signaux_arriere(sim.drop(columns=["cote_ref"])).columns
