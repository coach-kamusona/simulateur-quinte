"""Corrections du 28/12/2026. © 2026 Coach Kamusona."""
from calibrate import executer_calibration
from scoring import lire_musique, note_forme


def test_une_11e_place_n_est_pas_une_victoire():
    assert lire_musique("11p1p10a(25)Da3a") == [0, 1, 0, "D", 3]
    assert note_forme("11p") == note_forme("0p") < note_forme("1p")


def test_calibration_sur_une_seule_journee_previent_sans_planter():
    r = executer_calibration([("2026-12-28", [], 1, "plat")] * 12)
    assert not r["succes"] and "2 journées" in r["message"]
