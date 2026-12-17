import math
import pandas as pd
import pytest

import scoring


def test_convertir_booleen():
    assert scoring.convertir_booleen(True) is True
    assert scoring.convertir_booleen(False) is False
    assert scoring.convertir_booleen("True") is True
    assert scoring.convertir_booleen("False") is False
    assert scoring.convertir_booleen("oui") is True
    assert scoring.convertir_booleen("non") is False
    assert scoring.convertir_booleen("1") is True
    assert scoring.convertir_booleen("0") is False
    assert scoring.convertir_booleen(None) is False
    assert scoring.convertir_booleen("valeur_inconnue", defaut=False) is False


def test_valider_poids():
    valides = scoring.valider_poids(scoring.POIDS_PAR_DEFAUT)
    assert math.isclose(sum(valides.values()), 100.0)

    with pytest.raises(ValueError):
        scoring.valider_poids({"forme": -1, "reussite": 10, "gains": 10, "cote": 10, "aptitude": 10})
    with pytest.raises(ValueError):
        scoring.valider_poids({"forme": 0, "reussite": 0, "gains": 0, "cote": 0, "aptitude": 0})
    with pytest.raises(ValueError):
        scoring.valider_poids({"forme": 10, "inconnue": 5})
    with pytest.raises(ValueError):
        scoring.valider_poids({"forme": float("nan"), "reussite": 10, "gains": 10, "cote": 10, "aptitude": 10})


def test_lire_musique_detail():
    assert scoring.lire_musique_detail("") == []
    assert scoring.lire_musique_detail(None) == []
    assert scoring.lire_musique_detail("1a3pDa(25)0a") == [(1, "a"), (3, "p"), ("D", "a"), (0, "a")]
    # Caractères inconnus ignorés sans lever d'erreur
    assert scoring.lire_musique_detail("1a?X2a") == [(1, "a"), (2, "a")]


def test_aptitude_inconnue_et_discipline_inconnue():
    note, statut = scoring.analyser_aptitude("1a2a3a", "Plat")
    assert note is None
    assert statut == "aucune_donnee"

    note2, statut2 = scoring.analyser_aptitude("1a2a", "DisciplineXYZ")
    assert note2 is None
    assert statut2 == "discipline_inconnue"


def test_validation_statistiques_incoherentes():
    anoms = scoring.valider_statistiques_partant({
        "num": 1, "nom": "Test", "courses": 5, "victoires": 6, "places": -1, "gains_carriere": -100,
    })
    assert len(anoms) >= 3


def test_dataframe_vide():
    res = scoring.calculer([])
    assert res.empty


def test_non_partant_chaine_false_conserve():
    partants = [{"num": 1, "nom": "A", "non_partant": "False", "musique": "1a2a"}]
    res = scoring.calculer(partants, discipline="Attelé")
    assert len(res) == 1
