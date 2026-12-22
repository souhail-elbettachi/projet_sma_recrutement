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
    assert 1 <= session["tours"] <= 3
    # Les votes sont les notes indépendantes : les arguments n'y sont pas recomptés
    assert session["votes"] == session["initiales"]


def test_les_postes_ont_une_categorie_et_se_filtrent():
    demonstration.charger_aleatoire(2, graine=1)
    assert {p["categorie"] for p in base.postes()} <= set(base.CATEGORIES)
    finance = base.postes("Finance")
    assert finance and all(p["categorie"] == "Finance" for p in finance)
    assert base.categories_presentes()[0] == "Informatique"


def test_ancien_poste_sans_categorie_devient_autre():
    # Poste écrit par une ancienne version (sans validation ni catégorie)
    with base.connexion() as c:
        c.execute("INSERT INTO postes (titre, donnees) VALUES (?, ?)", ("Ancien poste", '{"competences": {}}'))
    assert base.postes("Autre")[0]["titre"] == "Ancien poste"


def test_les_agents_ne_voient_pas_la_categorie():
    poste_id = demonstration.charger_aleatoire(2, graine=1)[0]
    for agent in base.CHAMPS_POSTE:
        poste, _ = base.vue_agent(poste_id, agent)
        assert "categorie" not in poste


def test_donnees_aleatoires_reproductibles_et_valides():
    demonstration.charger_aleatoire(5, graine=7)
    premiere = [c["nom"] for p in base.postes() for c in base.candidats(p["id"])]
    assert len(premiere) == 5 * len(demonstration.MODELES)
    for p in base.postes():
        for c in base.candidats(p["id"]):
            assert set(c["competences"]) == set(p["competences"])
            assert all(0 <= v <= 5 for v in c["competences"].values())
            assert 2 <= c["niveau_etudes"] <= 8 and all(1 <= v <= 5 for v in c["entretien"].values())
    base.supprimer("postes", base.postes()[0]["id"])
    for p in base.postes():
        base.supprimer("postes", p["id"])
    demonstration.charger_aleatoire(5, graine=7)
    assert premiere == [c["nom"] for p in base.postes() for c in base.candidats(p["id"])]


def test_noms_aleatoires_toujours_distincts():
    poste_id = demonstration.charger_aleatoire(1, graine=3)[0]
    demonstration.ajouter_candidats_aleatoires(poste_id, 45)
    noms = [c["nom"] for c in base.candidats(poste_id)]
    assert len(noms) == len(set(noms)) == 46


def test_vue_agent_limitee_aux_candidats_choisis():
    poste_id = demonstration.charger()
    ids = [c["id"] for c in base.candidats(poste_id)][:2]
    _, candidats = base.vue_agent(poste_id, "technique", ids)
    assert set(candidats) == {f"C{i}" for i in ids}
    assert base.candidats(poste_id, ids) == base.candidats(poste_id)[:2]


def test_session_avec_une_selection_de_candidats():
    poste_id = demonstration.charger_aleatoire(6, graine=5)[0]
    choisis = [c["id"] for c in base.candidats(poste_id)][1:4]
    execution = subprocess.run([sys.executable, str(RACINE / "lancer_session.py"), str(poste_id),
                                *map(str, choisis)], capture_output=True, text=True, timeout=90)
    assert execution.returncode == 0, execution.stderr
    session = base.sessions()[0]
    assert set(session["noms"]) == {f"C{i}" for i in choisis}
    assert set(session["initiales"]["technique"]) == set(session["noms"])
    assert session["categorie"] == "Informatique"


def test_selection_invalide_refusee():
    poste_id = demonstration.charger_aleatoire(3, graine=5)[0]
    autre_poste = demonstration.charger_aleatoire(3, graine=5)[1]
    intrus = base.candidats(autre_poste)[0]["id"]
    ids = [base.candidats(poste_id)[0]["id"], intrus]
    execution = subprocess.run([sys.executable, str(RACINE / "lancer_session.py"), str(poste_id),
                                *map(str, ids)], capture_output=True, text=True, timeout=90)
    assert execution.returncode == 1 and "n'appartient pas" in execution.stderr
