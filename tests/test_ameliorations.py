"""Tests des améliorations : votes indépendants, compromis, données manquantes,
correspondance souple, veto, validation, modification, décision, explications."""

import copy

import pytest

from recrutement import base, demonstration
from recrutement.evaluation import (correspond, evaluer_comportemental, evaluer_experience, evaluer_formation,
                                    evaluer_technique)
from recrutement.negociation import PROFILS, Raisonnement
from recrutement.presentation import export_csv
from recrutement.validation import valider_candidat, valider_poste
from recrutement.vote import ecarts_pour_gagner, vote_pondere


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setenv("BASE_RECRUTEMENT", str(tmp_path / "test.db"))


def _eval(note, reserves=()):
    return {"note": note, "reserves": list(reserves)}


# --- 1. Pas de double comptage --------------------------------------------

def test_le_vote_ignore_les_arguments_mais_l_opinion_les_integre():
    agent = Raisonnement("technique", {"C1": _eval(90)})
    agent.recevoir_argument("C1", "comportemental", {"gravite": "bloquante", "texte": "équipe 1/5"})
    assert agent.opinion("C1") < 90
    assert agent.vote("C1") == 90


# --- 2. Candidat de compromis -----------------------------------------------

def test_un_compromis_peut_etre_propose_au_tour_2():
    # A : mon préféré mais détesté des autres ; B : un peu moins bien pour moi, apprécié de tous
    agent = Raisonnement("technique", {"A": _eval(90), "B": _eval(86), "C": _eval(40)})
    agent.connaitre("experience", {"A": 20, "B": 75, "C": 90})
    agent.connaitre("formation", {"A": 30, "B": 80, "C": 50})
    assert agent.proposer(1) == "A"
    assert agent.proposer(2) == "B"  # B reste dans ma tolérance (90 − 86 ≤ concession)


def test_le_compromis_reste_dans_la_tolerance_de_l_agent():
    concession = PROFILS["technique"]["concession"]
    agent = Raisonnement("technique", {"A": _eval(90), "B": _eval(90 - concession - 5)})
    agent.connaitre("experience", {"A": 10, "B": 100})
    assert agent.proposer(2) == "A"  # B est trop loin de son préféré : pas de concession excessive


def test_on_ne_memorise_pas_ses_propres_avis():
    agent = Raisonnement("technique", {"A": _eval(50)})
    agent.connaitre("technique", {"A": 0})
    assert agent.compromis("A") == 50


# --- 4. Données manquantes ----------------------------------------------------

POSTE = copy.deepcopy(demonstration.POSTE)


def test_competence_inconnue_n_est_pas_un_zero():
    lacunaire = {"competences": {"Python": 4, "SQL": 3, "Git": 3, "Docker": None}}
    zero = {"competences": {"Python": 4, "SQL": 3, "Git": 3, "Docker": 0}}
    inconnu = evaluer_technique(POSTE, lacunaire)
    assert inconnu["note"] > evaluer_technique(POSTE, zero)["note"]
    # la note porte sur les seules compétences connues
    sans_docker = {**POSTE, "competences": {k: v for k, v in POSTE["competences"].items() if k != "Docker"}}
    assert inconnu["note"] == evaluer_technique(sans_docker, lacunaire)["note"]
    assert inconnu["inconnues"] == ["Docker"] and "non renseigné" in inconnu["justification"]


def test_competence_obligatoire_inconnue_donne_une_reserve_mineure():
    resultat = evaluer_technique(POSTE, {"competences": {"Python": None, "SQL": 3}})
    assert [r["gravite"] for r in resultat["reserves"]] == ["mineure"]


def test_entretien_incomplet_sans_reserve_bloquante():
    entretien = {"communication": 4, "travail_equipe": None, "resolution_problemes": 4, "adaptabilite": 4}
    resultat = evaluer_comportemental(POSTE, {"entretien": entretien})
    assert resultat["note"] == 75.0 and resultat["reserves"] == []


def test_aucune_donnee_donne_une_note_neutre():
    resultat = evaluer_comportemental(POSTE, {"entretien": {q: None for q in POSTE["qualites"]}})
    assert resultat["note"] == 50.0 and "neutre" in resultat["justification"]


# --- 5. Correspondance souple et certifications utiles ------------------------

@pytest.mark.parametrize("a, b", [("API", "apis"), ("Données", "donnees"), ("Informatique", "Génie informatique"),
                                  ("réseaux sociaux", "Réseaux sociaux"), ("Kubernetes", "kubernetes (CKA)")])
def test_correspondance_souple(a, b):
    assert correspond(a, b)


@pytest.mark.parametrize("a, b", [("Génie civil", "Génie logiciel"), ("Finance", "Biologie"), ("web", "")])
def test_pas_de_correspondance_abusive(a, b):
    assert not correspond(a, b)


def test_themes_et_domaine_avec_variantes():
    candidat = {"annees_experience": 3, "projets": [{"themes": ["Web", "APIs", "Donnees"]}]}
    assert evaluer_experience(POSTE, candidat)["note"] == 100.0
    profil = {"niveau_etudes": 5, "domaine_etudes": "Génie Logiciel", "certifications": ["AWS", "Azure", "Scrum"]}
    assert evaluer_formation(POSTE, profil)["reserves"] == []


def test_seules_les_certifications_utiles_comptent():
    base_profil = {"niveau_etudes": 5, "domaine_etudes": "Informatique"}
    utiles = evaluer_formation(POSTE, {**base_profil, "certifications": ["AWS", "Azure", "Scrum"]})
    inutiles = evaluer_formation(POSTE, {**base_profil, "certifications": ["Permis B", "PSC1", "TOEIC"]})
    assert utiles["note"] == 100.0 and inutiles["note"] == 85.0
    assert "0 certification(s) utile(s) sur 3" in inutiles["justification"]


# --- 6. Droit de veto réglable ------------------------------------------------

def test_sans_droit_de_veto_une_reserve_bloquante_n_ecarte_pas():
    bloquant = _eval(60, [{"gravite": "bloquante", "texte": "x"}])
    assert Raisonnement("comportemental", {"A": bloquant}).veto("A")
    sans = Raisonnement("comportemental", {"A": bloquant}, droit_veto=False)
    assert not sans.veto("A") and sans.acceptables(1) == ["A"]


# --- 10. Validation -------------------------------------------------------------

def test_validation_poste():
    assert valider_poste(demonstration.POSTE) == []
    mauvais = {**demonstration.POSTE, "competences": {"Python": {"niveau": 9, "obligatoire": True}},
               "poids": {"technique": 1}, "veto": ["inconnu"]}
    erreurs = valider_poste(mauvais)
    assert len(erreurs) == 3 and any("Python" in e for e in erreurs)


def test_validation_candidat_accepte_les_valeurs_inconnues():
    profil = demonstration.CANDIDATS["Salma (fictive)"]
    assert valider_candidat(profil) == []
    assert valider_candidat({**profil, "competences": {"Python": None}, "domaine_etudes": ""}) == []
    assert valider_candidat({**profil, "competences": {"Python": 7}, "entretien": {"communication": 0}})


def test_enregistrement_refuse_avec_message_clair():
    with pytest.raises(base.DonneesInvalides) as erreur:
        base.ajouter_poste("", {**demonstration.POSTE, "niveau_etudes": "bac+5"})
    assert len(erreur.value.erreurs) == 2


# --- 15. Modification -----------------------------------------------------------

def test_modifier_poste_et_candidat():
    poste_id = demonstration.charger()
    base.modifier_poste(poste_id, "Nouveau titre", {**demonstration.POSTE, "experience_min": 5})
    assert base.poste(poste_id)["titre"] == "Nouveau titre" and base.poste(poste_id)["experience_min"] == 5
    candidat = base.candidats(poste_id)[0]
    base.modifier_candidat(candidat["id"], "Renommé (fictif)", {**candidat, "annees_experience": 12})
    modifie = base.candidats(poste_id)[0]
    assert modifie["nom"] == "Renommé (fictif)" and modifie["annees_experience"] == 12
    with pytest.raises(base.DonneesInvalides):
        base.modifier_candidat(candidat["id"], "x", {**candidat, "annees_experience": -1})


def test_ancien_poste_sans_certifications_utiles_reste_lisible():
    poste_id = demonstration.charger()
    ancien = {k: v for k, v in demonstration.POSTE.items() if k != "certifications_utiles"}
    base.modifier_poste(poste_id, "Ancien", ancien)
    poste, _ = base.vue_agent(poste_id, "formation")
    assert poste["certifications_utiles"] == []


# --- 13. Décision du recruteur ----------------------------------------------------

def test_decisions_conservees_dans_l_ordre():
    session_id = base.enregistrer_session("Poste", {"x": 1})
    base.enregistrer_decision(session_id, "C1", "", "C1", "pondere")
    base.enregistrer_decision(session_id, None, "budget gelé", "C1", "borda")
    historique = base.decisions(session_id)
    assert [d["candidat"] for d in historique] == [None, "C1"]
    assert historique[0]["motif"] == "budget gelé" and historique[0]["recommandation"] == "C1"


# --- 16. Explications -------------------------------------------------------------

VOTES = {"technique": {"A": 80, "B": 60}, "experience": {"A": 70, "B": 60}}
POIDS = {"technique": 1, "experience": 3}


def test_ecarts_pour_gagner():
    ecarts = ecarts_pour_gagner(VOTES, POIDS, "B")
    # écart pondéré 12,5 : +50 sur la technique (poids 1/4), +16,7 sur l'expérience (poids 3/4)
    assert ecarts == {"technique": None, "experience": 16.7}
    nouveaux = {**VOTES, "experience": {"A": 70, "B": 60 + ecarts["experience"]}}
    scores = vote_pondere(nouveaux, POIDS)
    assert scores["B"] > scores["A"]
    assert ecarts_pour_gagner(VOTES, POIDS, "A") == {"technique": 0.0, "experience": 0.0}


def test_ecarts_ignorent_les_rivaux_inadmissibles():
    assert ecarts_pour_gagner(VOTES, POIDS, "B", inadmissibles=["A"]) == {"technique": 0.0, "experience": 0.0}


def test_export_csv():
    votes = {a: {"C1": 80, "C2": 40} for a in ("technique", "experience", "formation", "comportemental")}
    texte = export_csv([("C1", 80), ("C2", 40)], {"C1": "Amine", "C2": "Omar"}, ["C2"], votes, {"C1": 80, "C2": 40})
    lignes = texte.strip().splitlines()
    assert lignes[0].startswith("Rang;Candidat;Score;Statut")
    assert lignes[1].startswith("1;Amine;80;Admissible") and "non satisfait" in lignes[2]


# --- Suggestions des formulaires et résumé de la négociation ------------------

def test_suggestions_sans_doublon_et_dans_l_ordre():
    from recrutement.catalogue import suggestions
    options = suggestions("certifications", "Finance", prioritaires=["Ma certif", "acca"], enregistrees=False)
    assert options[:2] == ["Ma certif", "acca"]  # valeurs actuelles en premier
    assert "ACCA" not in options  # doublon (casse ignorée)
    assert options.index("DSCG") < options.index("AWS")  # catégorie du poste avant les autres


def test_suggestions_reprennent_les_valeurs_enregistrees():
    from recrutement.catalogue import suggestions
    poste_id = demonstration.charger()
    candidat = base.candidats(poste_id)[0]
    base.modifier_candidat(candidat["id"], candidat["nom"], {**candidat, "certifications": ["Certif maison"]})
    assert "Certif maison" in suggestions("certifications", "Informatique")


def test_resume_des_tours():
    from recrutement.presentation import resume_tours
    journal = [
        {"auteur": "coordinateur", "type": "tour", "tour": 1, "cloture": False},
        {"auteur": "technique", "type": "proposition", "tour": 1, "candidat": "C1", "opinion": 80},
        {"auteur": "technique", "type": "arguments", "tour": 1,
         "reserves": {"C2": [{"texte": "SQL 1/5", "gravite": "bloquante"}]}},
        {"auteur": "technique", "type": "position", "tour": 1, "avis": {"C1": True, "C2": False}, "preference": "C1"},
        {"auteur": "coordinateur", "type": "consensus", "tour": 1, "candidat": "C1"},
        {"auteur": "coordinateur", "type": "tour", "tour": 2, "cloture": True},
    ]
    tours = resume_tours(journal)
    assert [t["tour"] for t in tours] == [1, 2] and tours[1]["cloture"]
    assert tours[0]["propositions"]["technique"] == ("C1", 80)
    assert tours[0]["reserves"]["technique"] == [("C2", "SQL 1/5", "bloquante")]
    assert tours[0]["consensus"] == "C1"
