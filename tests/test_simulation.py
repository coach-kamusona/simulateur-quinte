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
