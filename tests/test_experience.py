"""L'expérience rejoue-t-elle bien le protocole des vrais agents ?"""

import subprocess
import sys
from pathlib import Path

import pytest

from experience import mesurer, negocier, reglages
from recrutement import base, demonstration, evaluation

RACINE = Path(__file__).parent.parent


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))


def test_meme_resultat_que_les_vrais_agents():
    for poste_id in demonstration.charger_tout(8, graine=2034):
        subprocess.run([sys.executable, str(RACINE / "lancer_session.py"), str(poste_id)], check=True,
                       capture_output=True, timeout=90)
        s = base.sessions()[0]
        r = negocier(s["poste"], s["profils"])
        assert {c: r[c] for c in r} == {c: s[c] for c in r}
        assert len(s["noms"]) - len(s["inadmissibles"]) >= 2  # la démonstration laisse un vrai choix


def test_reproductible_et_reglages_retablis():
    avant = dict(evaluation.PENALITES)
    with reglages(2, 2):
        assert evaluation.PENALITES["mineure"] == 2 * avant["mineure"]
    assert evaluation.PENALITES == avant
    assert mesurer(30, 4, 1) == mesurer(30, 4, 1)
