from unittest.mock import patch
import numpy as np
from scipy.optimize import OptimizeResult

import calibrate


def test_calibration_donnees_insuffisantes():
    res = calibrate.executer_calibration([])
    assert res["succes"] is False


def test_calibration_optimiseur_en_echec():
    courses = [
        ("2026-01-01", [{"num": 1, "nom": "A", "musique": "1a"}, {"num": 2, "nom": "B", "musique": "2a"}], 1, "Attelé")
        for _ in range(12)
    ]
    faux_echec = OptimizeResult(x=np.array([30, 20, 15, 15, 15]), fun=2.0, success=False, message="Échec simulé")
    with patch("calibrate.minimize", return_value=faux_echec):
        res = calibrate.executer_calibration(courses)
        assert res["succes"] is False
        assert "Échec" in res["message"]
