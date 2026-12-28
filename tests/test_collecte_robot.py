"""Le robot du soir : bon jour, rattrapage, retards de GitHub. © 2026 Coach Kamusona."""
import datetime as dt

import collect


def _joue(monkeypatch, tmp_path, moment, quand, vides=()):
    fait = []
    monkeypatch.setattr(collect, "DOSSIER", tmp_path)
    for j in vides:
        (tmp_path / f"{j}_matin.csv").write_text("num\n1\n")
    monkeypatch.setattr(collect, "collecter", lambda jour, m: fait.append((jour.isoformat(), m)))
    collect.executer(moment, dt.datetime.fromisoformat(quand))
    return fait


def test_soir_avant_et_apres_minuit(monkeypatch, tmp_path):
    assert _joue(monkeypatch, tmp_path, "soir", "2026-12-28T23:41:00") == [("2026-12-28", "soir")]
    assert _joue(monkeypatch, tmp_path, "soir", "2026-12-29T00:20:00") == [("2026-12-28", "soir")]


def test_soir_tres_en_retard_lance_comme_un_matin(monkeypatch, tmp_path):
    assert _joue(monkeypatch, tmp_path, "matin", "2026-12-29T01:15:00") == [("2026-12-28", "soir")]


def test_le_matin_rattrape_les_soirs_vides(monkeypatch, tmp_path):
    (tmp_path / "2026-12-26_soir.csv").write_text("num,arrivee\n1,4-18-7\n")
    fait = _joue(monkeypatch, tmp_path, "matin", "2026-12-28T10:37:00", ["2026-12-25", "2026-12-26", "2026-12-27"])
    assert fait == [("2026-12-28", "matin"), ("2026-12-27", "soir"), ("2026-12-25", "soir")]      # le 26 est déjà bon
