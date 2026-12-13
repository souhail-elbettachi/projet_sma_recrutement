"""Tests :  python -m pytest"""

import subprocess
import sys
from pathlib import Path

import pytest

from recrutement import base, demonstration
from recrutement.evaluation import evaluer_technique
from recrutement.negociation import Raisonnement
from recrutement.vote import borda, classer, copeland, vote_pondere

RACINE = Path(__file__).parent.parent
BULLETINS = {"a": {"x": 90, "y": 80}, "b": {"x": 90, "y": 80}, "c": {"x": 10, "y": 80}}


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))


def test_les_methodes_peuvent_diverger():
    poids = {"a": 1, "b": 1, "c": 1}
    assert vote_pondere(BULLETINS, poids)["y"] > vote_pondere(BULLETINS, poids)["x"]
    assert borda(BULLETINS)["x"] > borda(BULLETINS)["y"]
    assert copeland(BULLETINS) == {"x": 1.0, "y": 0.0}


def test_inadmissible_toujours_dernier():
    assert classer("borda", BULLETINS, {"a": 1, "b": 1, "c": 1}, inadmissibles=["x"])[-1][0] == "x"


def test_competence_obligatoire_manquante():
    poste = {"competences": {"Python": {"niveau": 4, "obligatoire": True}}}
    resultat = evaluer_technique(poste, {"competences": {"Python": 1}})
    assert resultat["reserves"][0]["gravite"] == "bloquante"


def test_un_argument_change_l_opinion_une_seule_fois():
    agent = Raisonnement("technique", {"C1": {"note": 90, "reserves": []}})
    reserve = {"gravite": "majeure", "texte": "travail en équipe faible"}
    agent.recevoir_argument("C1", "comportemental", reserve)
    agent.recevoir_argument("C1", "comportemental", reserve)
    assert agent.opinion("C1") == 84.0


def test_cloisonnement_des_donnees():
    poste_id = demonstration.charger()
    _, candidats = base.vue_agent(poste_id, "technique")
    assert all(set(profil) == {"competences"} for profil in candidats.values())


def test_session_complete_avec_les_vrais_agents():
    """Nécessite que le port 5222 (serveur XMPP intégré) soit libre."""
    poste_id = demonstration.charger()
    execution = subprocess.run([sys.executable, str(RACINE / "lancer_session.py"), str(poste_id)],
                               capture_output=True, text=True, timeout=90)
    assert execution.returncode == 0, execution.stderr
    session = base.sessions()[0]
    salma = next(c for c, nom in session["noms"].items() if nom.startswith("Salma"))
    assert session["consensus"] == salma
    assert session["tours"] == 2
