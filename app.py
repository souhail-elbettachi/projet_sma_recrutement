"""Interface graphique :  streamlit run app.py"""

import hashlib
import json
import os
import random
import subprocess
import sys
import threading
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from recrutement import base, demonstration, espaces, importation, lecture_cv
from recrutement.catalogue import suggestions
from recrutement.evaluation import AGENTS, QUALITES
from recrutement.presentation import (GRAVITES, arguments_entendus, axes_radar, export_csv, journal_ordonne,
                                      nom_agent, phrase, phrase_progres, resume_tours)
from recrutement.lecture_cv import simple
from recrutement.vote import METHODES, classer, ecarts_pour_gagner, vote_pondere

RACINE = Path(__file__).parent
ICONES = {"technique": ":material/code:", "experience": ":material/work_history:", "formation": ":material/school:",
          "comportemental": ":material/handshake:", "coordinateur": ":material/hub:"}  # avatars des messages
COURTS = {"technique": "Technique", "experience": "Expérience", "formation": "Formation",
          "comportemental": "Comportement"}
INCONNU = "non renseigné"
LECTURES_IA_MAX = 15  # par visite, pour préserver le quota gratuit
PAGES = {}  # pages de navigation, remplies en bas du fichier


def court(agent: str) -> str:
    return COURTS[agent]


def valeur(v, suffixe="/5") -> str:
    return INCONNU if v is None else f"{v:g}{suffixe}"


def adresse() -> dict:
    """Paramètres à garder dans l'adresse quand on change de page (espace du visiteur)."""
    espace = st.session_state.get("espace")
    return {"espace": espace} if espace else {}


def sur_telephone() -> bool:
    return "Mobi" in (st.context.headers.get("User-Agent") or "")


def tableau(lignes: list) -> None:
    """Tableau ; sur téléphone, une fiche par ligne pour ne rien couper."""
    if not sur_telephone():
        st.table(lignes)
        return
    for ligne in lignes:
        with st.container(border=True):
            (titre, premier), *reste = ligne.items()
            st.markdown(f"**{premier}**" if titre in ("Candidat", "Agent", "Champ", "Méthode")
                        else f"**{titre} {premier}**")
            st.markdown("  \n".join(f"{c} : {v}" for c, v in reste))


def choisir_ligne(lignes: list, cle: str, hauteur: int, aide: str) -> int | None:
    """Tableau dont on choisit une ligne (liste de boutons sur téléphone). Renvoie son rang."""
    if sur_telephone():
        choix = st.session_state.get(cle)
        for i, ligne in enumerate(lignes):
            titre, *reste = [str(v) for v in ligne.values()]
            if st.button(f"**{titre}**  \n" + " · ".join(reste[:3]), key=f"{cle}_{i}", width="stretch",
                         type="primary" if choix == i else "secondary"):
                st.session_state[cle] = None if choix == i else i
                st.rerun()
            if choix == i:
                return i  # la fiche s'affiche sous la ligne choisie ; un second appui rouvre la liste
        return None
    selection = st.dataframe(lignes, hide_index=True, on_select="rerun", selection_mode="single-row", key=cle,
                             width="stretch", height=min(38 + 35 * len(lignes), hauteur))
    rangs = [r for r in selection.selection.rows if r < len(lignes)]
    if not rangs:
        st.caption(aide)
    return rangs[0] if rangs else None


def filtre_categorie(cle: str, conteneur=st):
    """Liste déroulante des catégories qui ont des postes ; renvoie None pour « Toutes »."""
    choix = conteneur.selectbox("Catégorie", ["Toutes"] + base.categories_presentes(), key=cle)
    return None if choix == "Toutes" else choix


def bouton_supprimer(libelle: str, cle: str, action, conteneur=st) -> None:
    """Suppression en deux temps : un premier clic demande confirmation."""
    if st.session_state.get(cle):
        st.warning("Confirmer la suppression ? Cette action est définitive.")
        oui, non, _ = st.columns([1, 1, 3])
        if oui.button("Oui, supprimer", key=f"{cle}o", type="primary"):
            action()
            st.session_state.pop(cle)
            st.rerun()
        if non.button("Annuler", key=f"{cle}n"):
            st.session_state.pop(cle)
            st.rerun()
    elif conteneur.button(libelle, key=f"{cle}b", icon=":material/delete:"):
        st.session_state[cle] = True
        st.rerun()


def enregistrer(action, message: str, prefixe: str) -> None:
    """Exécute un enregistrement ; affiche les erreurs de validation au lieu de planter.
    En cas de succès, le brouillon du formulaire (clés commençant par `prefixe`) est effacé."""
    try:
        action()
    except base.DonneesInvalides as erreur:
        st.error("Enregistrement refusé :\n" + "\n".join(f"- {e}" for e in erreur.erreurs))
        return
    for cle in [c for c in st.session_state if str(c).startswith(prefixe)]:
        del st.session_state[cle]
    st.session_state["message"] = message
    st.rerun()


def choix_avec_suggestions(libelle, options, actuel, cle, placeholder="Choisissez ou tapez une valeur"):
    """Liste déroulante avec suggestions, où l'on peut aussi saisir une nouvelle valeur."""
    return st.selectbox(libelle, options, index=options.index(actuel) if actuel in options else None, key=cle,
                        accept_new_options=True, placeholder=placeholder)


def multi_avec_suggestions(libelle, options, actuels, cle, aide=None):
    return st.multiselect(libelle, options, default=[a for a in actuels if a in options], key=cle,
                          accept_new_options=True, placeholder="Choisissez ou tapez puis Entrée", help=aide)


# ---------------------------------------------------------------------------
# Postes
# ---------------------------------------------------------------------------

def formulaire_poste(existant: dict | None = None):
    """Formulaire de création (existant=None) ou de modification d'un poste."""
    k = f"fp{existant['id']}_" if existant else "fpnouveau_"
    e = existant or {}
    haut = st.columns([1, 2])
    categorie = haut[0].selectbox("Catégorie", base.CATEGORIES, key=f"{k}cat",
                                  index=base.CATEGORIES.index(e.get("categorie", base.CATEGORIE_DEFAUT)))
    with haut[1]:
        titre = choix_avec_suggestions("Intitulé du poste", suggestions("titres", categorie, [e.get("titre")]),
                                       e.get("titre"), f"{k}titre")

    st.markdown("##### Compétences techniques")
    actuelles = list(e.get("competences", {}).items())
    nb_lignes = st.session_state.setdefault(f"{k}lignes", max(3, len(actuelles) + 1))
    options = suggestions("competences", categorie, [n for n, _ in actuelles])
    lignes = []
    for i in range(nb_lignes):
        nom, exigence = actuelles[i] if i < len(actuelles) else (None, {"niveau": 3, "obligatoire": False})
        c1, c2, c3 = st.columns([3, 2, 1], vertical_alignment="bottom")
        with c1:
            choisi = choix_avec_suggestions(f"Compétence {i + 1}", options, nom, f"{k}nc{i}")
        lignes.append((choisi, c2.number_input("Niveau requis (1 à 5)", 1, 5, exigence["niveau"], key=f"{k}nv{i}"),
                       c3.checkbox("Obligatoire", exigence["obligatoire"], key=f"{k}ob{i}")))
    if st.button("Ajouter une ligne", key=f"{k}plus", icon=":material/add:"):
        st.session_state[f"{k}lignes"] += 1
        st.rerun(scope="fragment")

    st.markdown("##### Expérience et formation")
    gauche, droite = st.columns(2)
    with gauche:
        experience = st.number_input("Années d'expérience minimales", 0.0, 30.0,
                                     float(e.get("experience_min", 2.0)), 0.5, key=f"{k}exp")
        themes = multi_avec_suggestions("Thèmes de projets recherchés",
                                        suggestions("themes", categorie, e.get("themes_projets", [])),
                                        e.get("themes_projets", []), f"{k}th")
    with droite:
        niveau = st.slider("Niveau d'études minimal (Bac+)", 1, 8, e.get("niveau_etudes", 3), key=f"{k}niv")
        domaines = multi_avec_suggestions("Domaines de formation acceptés",
                                          suggestions("domaines", categorie, e.get("domaines_formation", [])),
                                          e.get("domaines_formation", []), f"{k}dom")
    certifications = multi_avec_suggestions(
        "Certifications utiles au poste", suggestions("certifications", categorie, e.get("certifications_utiles", [])),
        e.get("certifications_utiles", []), f"{k}cert", aide="Vide : toutes les certifications comptent.")

    st.markdown("##### Savoir-être et vote")
    gauche, droite = st.columns(2)
    with gauche:
        st.caption("Importance des qualités (1 à 3)")
        qualites = {c: st.slider(n, 1, 3, e.get("qualites", {}).get(c, 2), key=f"{k}q{c}") for c, n in QUALITES.items()}
    with droite:
        st.caption("Poids de chaque agent dans le vote pondéré (1 à 5)")
        poids = {a: st.slider(court(a), 1, 5, int(e.get("poids", {}).get(a, 2)), key=f"{k}w{a}") for a in AGENTS}
    veto = st.multiselect("Agents dont une réserve bloquante écarte le candidat (droit de veto)", list(AGENTS),
                          default=e.get("veto", list(AGENTS)), format_func=court, key=f"{k}veto", placeholder="Aucun",
                          help="Sans droit de veto, une réserve bloquante pèse dans la négociation "
                               "mais n'écarte pas le candidat.")

    if st.button("Enregistrer le poste", type="primary", key=f"{k}ok", icon=":material/save:"):
        noms_saisis = [n.strip().lower() for n, _, _ in lignes if n and n.strip()]
        if len(set(noms_saisis)) < len(noms_saisis):
            st.error("Une compétence est présente deux fois : gardez une seule ligne.")
            return
        donnees = {
            "categorie": categorie,
            "competences": {n.strip(): {"niveau": int(v), "obligatoire": o} for n, v, o in lignes if n and n.strip()},
            "experience_min": experience, "themes_projets": themes,
            "niveau_etudes": niveau, "domaines_formation": domaines, "certifications_utiles": certifications,
            "qualites": qualites, "poids": poids, "veto": veto}
        titre = (titre or "").strip()
        if existant:
            enregistrer(lambda: base.modifier_poste(existant["id"], titre, donnees), "Poste modifié.", k)
        else:
            enregistrer(lambda: base.ajouter_poste(titre, donnees), "Poste enregistré.", k)


@st.dialog("Nouveau poste", width="large")
def dialogue_nouveau_poste():
    formulaire_poste()


@st.dialog("Modifier le poste", width="large")
def dialogue_modifier_poste(p):
    formulaire_poste(p)


def fiche_poste(p: dict, nb_candidats: int):
    with st.container(border=True):
        st.markdown(f"### {p['titre']}")
        st.caption(f"{p['categorie']} · poste n° {p['id']} · {nb_candidats} candidat(s)")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Compétences**")
            for n, e in p["competences"].items():
                st.markdown(f"- {n} : niveau {e['niveau']}" + (" · **obligatoire**" if e["obligatoire"] else ""))
        with c2:
            st.markdown("**Expérience · Formation**")
            st.markdown(f"- {p['experience_min']:g} an(s) minimum\n"
                        f"- Projets : {', '.join(p['themes_projets']) or '—'}\n"
                        f"- Bac+{p['niveau_etudes']} en {', '.join(p['domaines_formation']) or 'tout domaine'}\n"
                        f"- Certifications utiles : {', '.join(p.get('certifications_utiles', [])) or 'toutes'}")
        with c3:
            st.markdown("**Savoir-être · Vote**")
            st.markdown("- Qualités : " + ", ".join(f"{QUALITES[q].lower()} {v}/3" for q, v in p["qualites"].items()))
            st.markdown("- Poids : " + ", ".join(f"{COURTS[a]} {v}" for a, v in p["poids"].items()))
            veto = p.get("veto", list(AGENTS))
            st.markdown("- Veto : " + (", ".join(COURTS[a] for a in veto) or "aucun"))
        actions = st.columns([1, 1, 1, 2])
        if actions[0].button("Modifier", key=f"mp{p['id']}", icon=":material/edit:"):
            dialogue_modifier_poste(p)
        if actions[1].button("Voir les candidats", key=f"vc{p['id']}", icon=":material/group:"):
            st.session_state["poste_choisi"] = p["id"]
            st.switch_page(PAGES["candidats"], query_params=adresse())
        bouton_supprimer("Supprimer", f"sp{p['id']}", lambda: base.supprimer("postes", p["id"]), actions[2])


def page_postes():
    st.header("Postes à pourvoir")
    haut = st.columns([2, 3, 2], vertical_alignment="bottom")
    categorie = filtre_categorie("cat_postes", haut[0])
    recherche = haut[1].text_input("Rechercher", placeholder="Intitulé ou compétence", key="rech_postes")
    cherche = simple(recherche)
    if haut[2].button("Nouveau poste", type="primary", icon=":material/add:", width="stretch"):
        dialogue_nouveau_poste()

    postes = [p for p in base.postes(categorie)
              if cherche in simple(p["titre"]) or any(cherche in simple(n) for n in p["competences"])]
    nombres = {p["id"]: len(base.candidats(p["id"])) for p in postes}
    if not postes:
        st.info("Aucun poste ne correspond. Créez-en un ou chargez des données de démonstration ci-dessous.")
    else:
        lignes = [{"Intitulé": p["titre"], "Catégorie": p["categorie"],
                   "Compétences (* obligatoire)": ", ".join(n + ("*" if e["obligatoire"] else "")
                                                            for n, e in p["competences"].items()),
                   "Expérience min.": f"{p['experience_min']:g} an(s)", "Études": f"Bac+{p['niveau_etudes']}",
                   "Candidats": nombres[p["id"]]} for p in postes]
        rang = choisir_ligne(lignes, f"tab_postes_{categorie}_{recherche}", 320,
                             "Cliquez sur une ligne (case à gauche) pour voir le détail, modifier ou supprimer.")
        if rang is not None:
            fiche_poste(postes[rang], nombres[postes[rang]["id"]])

    with st.expander("Données de démonstration"):
        st.caption("Le scénario pédagogique est écrit pour provoquer des désaccords. "
                   "Les données aléatoires servent à tester vite : une graine donne toujours les mêmes données.")
        if st.button("Charger le scénario pédagogique (4 candidats)"):
            demonstration.charger()
            st.session_state["message"] = "Poste et candidats fictifs ajoutés."
            st.rerun()
        gauche, droite, bouton = st.columns([1, 1, 2], vertical_alignment="bottom")
        nombre = gauche.number_input("Candidats par poste", 2, 30, 8)
        graine = droite.number_input("Graine (0 = au hasard)", 0, 99999, 0)
        if bouton.button("Générer des postes et des candidats aléatoires"):
            ids = demonstration.charger_aleatoire(int(nombre), int(graine) or None)
            st.session_state["message"] = f"{len(ids)} postes ajoutés, avec {int(nombre)} candidats fictifs chacun."
            st.rerun()


# ---------------------------------------------------------------------------
# Candidats
# ---------------------------------------------------------------------------

def formulaire_candidat(poste: dict, existant: dict | None = None, prerempli: dict | None = None, source: str = ""):
    """Formulaire de création (existant=None) ou de modification d'un candidat.
    `prerempli` : valeurs lues dans un CV, identifié par `source` ; rien n'est enregistré sans validation."""
    k = f"fc{existant['id']}_" if existant else f"fcnouveau{poste['id']}_{source}"
    e = existant or prerempli or {}
    categorie = poste["categorie"]
    nom = st.text_input("Nom ou pseudonyme (jamais transmis aux agents)", e.get("nom", ""), key=f"{k}nom")

    st.markdown("##### Compétences du poste")
    st.caption("Laissez « non renseigné » si vous ne savez pas : elle ne comptera pas 0. "
               "Une compétence obligatoire non renseignée donne une réserve « à vérifier ».")
    niveaux = [INCONNU, 0, 1, 2, 3, 4, 5]
    competences, colonnes = {}, st.columns(2)
    for i, n in enumerate(poste["competences"]):
        actuel = e.get("competences", {}).get(n)
        requis = poste["competences"][n]["niveau"]
        with colonnes[i % 2]:
            choix = st.select_slider(f"{n} (requis : {requis})", niveaux, INCONNU if actuel is None else actuel,
                                     key=f"{k}comp{n}")
        competences[n] = None if choix == INCONNU else choix

    st.markdown("##### Expérience et formation")
    gauche, droite = st.columns(2)
    themes_actuels = [t for p in e.get("projets", []) for t in p.get("themes", [])]
    with gauche:
        annees_actuelles = e.get("annees_experience")
        annees = st.number_input("Années d'expérience", 0.0, 60.0,
                                 None if annees_actuelles is None else float(annees_actuelles), 0.5,
                                 key=f"{k}ann", placeholder="Non renseigné")
        themes = multi_avec_suggestions("Thèmes des projets réalisés",
                                        suggestions("themes", categorie, poste["themes_projets"] + themes_actuels),
                                        themes_actuels, f"{k}th")
    with droite:
        niveau_actuel = e.get("niveau_etudes")
        niveau = st.select_slider("Niveau d'études (Bac+)", [INCONNU, *range(9)],
                                  INCONNU if niveau_actuel is None else int(niveau_actuel), key=f"{k}niv")
        niveau = None if niveau == INCONNU else niveau
        domaine = choix_avec_suggestions(
            "Domaine de formation",
            suggestions("domaines", categorie, poste["domaines_formation"] + [e.get("domaine_etudes")]),
            e.get("domaine_etudes"), f"{k}dom", placeholder="Non renseigné")
    certifications = multi_avec_suggestions(
        "Certifications",
        suggestions("certifications", categorie, poste.get("certifications_utiles", []) + e.get("certifications", [])),
        e.get("certifications", []), f"{k}cert")

    st.markdown("##### Entretien structuré (1 à 5, rempli par le recruteur)")
    notes = ["non évalué", 1, 2, 3, 4, 5]
    entretien, colonnes = {}, st.columns(2)
    for i, (c, n) in enumerate(QUALITES.items()):
        actuel = e.get("entretien", {}).get(c)
        with colonnes[i % 2]:
            choix = st.select_slider(n, notes, "non évalué" if actuel is None else actuel, key=f"{k}e{c}")
        entretien[c] = None if choix == "non évalué" else choix

    if st.button("Enregistrer le candidat", type="primary", key=f"{k}ok", icon=":material/save:"):
        # un seul projet saisi ; on garde le détail des projets si les thèmes n'ont pas changé
        projets = e["projets"] if existant and themes == themes_actuels else [{"titre": "Projets", "themes": themes}]
        donnees = {"competences": competences, "annees_experience": annees, "projets": projets,
                   "niveau_etudes": niveau, "domaine_etudes": (domaine or "").strip(),
                   "certifications": certifications, "entretien": entretien}
        if existant:
            enregistrer(lambda: base.modifier_candidat(existant["id"], nom.strip(), donnees), "Candidat modifié.", k)
        else:
            enregistrer(lambda: base.ajouter_candidat(poste["id"], nom.strip(), donnees), "Candidat enregistré.", k)


@st.dialog("Nouveau candidat", width="large")
def dialogue_nouveau_candidat(poste):
    formulaire_candidat(poste)


@st.dialog("Nouveau candidat depuis un CV", width="large")
def dialogue_cv(poste):
    st.markdown(f"Poste : **{poste['titre']}**. Le CV préremplit le formulaire ; **vous vérifiez avant d'enregistrer**.")
    avec_ia = False
    if lecture_cv.ia_configuree():
        avec_ia = st.toggle("Utiliser Gemini (facultatif : service externe, parfois indisponible)" if
                            not lecture_cv.ia_locale() else "Utiliser l'IA locale", value=False, key="cv_ia")
        if avec_ia and not lecture_cv.ia_locale():
            st.warning(f"**CV fictifs seulement.** Le CV entier est envoyé à {lecture_cv.ia_hote()} et peut être "
                       "réutilisé par ce service.", icon=":material/privacy_tip:")
    fichier = st.file_uploader("CV au format PDF", type=["pdf"], key=f"cv{poste['id']}", max_upload_size=5)
    if not fichier:
        st.caption("Le fichier n'est pas conservé : seules les valeurs que vous enregistrez le sont.")
        return
    contenu = fichier.getvalue()
    source = f"cv{hashlib.sha256(contenu).hexdigest()[:10]}{'ia' if avec_ia else ''}_"
    source += f"{st.session_state.get('essais_cv', 0)}_"  # un nouvel essai repart d'un formulaire neuf
    cache = st.session_state.get("lecture_cv")
    if not cache or cache[0] != (poste["id"], source):  # une seule lecture par fichier
        try:
            if avec_ia:
                st.session_state["lectures_ia"] = st.session_state.get("lectures_ia", 0) + 1
                if st.session_state["lectures_ia"] > LECTURES_IA_MAX:
                    avec_ia = False
                    st.info("Limite de lectures par IA atteinte pour cette visite : lecture par règles.")
            with st.spinner("Lecture du CV… (jusqu'à une minute si l'IA est surchargée)" if avec_ia else "Lecture du CV…"):
                cache = ((poste["id"], source), lecture_cv.lire_cv(contenu, poste, avec_ia))
        except lecture_cv.CvIllisible as erreur:
            st.error(f"Lecture impossible : {erreur}.")
            return
        st.session_state["lecture_cv"] = cache
    lu = cache[1]
    st.success(f"{len(lu['preuves'])} information(s) trouvée(s) · lecture par {lu['lecteur']}")
    if lu["remarques"]:
        st.warning("**À vérifier**\n" + "\n".join(f"- {r}" for r in lu["remarques"]))
    if avec_ia and not lu["lecteur"].startswith("IA") and st.button("Réessayer avec l'IA", icon=":material/refresh:"):
        st.session_state["essais_cv"] = st.session_state.get("essais_cv", 0) + 1
        st.rerun(scope="fragment")
    donnees = lu["donnees"]
    estimes = lecture_cv.estimations_applicables(lu, poste)
    if estimes:
        niveaux = ", ".join(f"{c} {n}/5" for c, n in estimes.items())
        if st.toggle(f"Niveaux estimés, à confirmer : {niveaux}", value=True, key=f"{source}estimer",
                     help="Le CV cite ces compétences sans niveau. Estimation : 3 si elle sert dans un projet ou un "
                          "emploi, 2 si elle est seulement citée. Désactivez pour laisser « non renseigné »."):
            donnees, source = lecture_cv.appliquer_estimations(lu, poste), f"{source}est_"
    with st.expander("D'où vient chaque valeur ?"):
        tableau([{"Champ": c, "Extrait du CV": t} for c, t in lu["preuves"].items()])
    formulaire_candidat(poste, prerempli={"nom": lu["nom"], **donnees}, source=source)


@st.dialog("Modifier le candidat", width="large")
def dialogue_modifier_candidat(poste, candidat):
    formulaire_candidat(poste, candidat)


@st.dialog("Importer des candidats", width="large")
def dialogue_import(poste):
    st.markdown(f"Poste : **{poste['titre']}**. Une ligne par candidat ; une cellule vide = « non renseigné ».")
    with st.expander("Format des colonnes"):
        st.markdown("\n".join(f"- `{c}` : {d}" for c, d in importation.FIXES.items()))
        st.markdown("- `competence:<nom>` : niveau de 0 à 5 pour chaque compétence du poste\n"
                    "- `entretien:<qualité>` : note de 1 à 5 (" + ", ".join(QUALITES) + ")")
    gauche, droite = st.columns(2)
    gauche.download_button("Modèle CSV", importation.modele(poste, "csv"), f"modele_{poste['id']}.csv",
                           "text/csv", icon=":material/download:")
    droite.download_button("Modèle Excel", importation.modele(poste, "xlsx"), f"modele_{poste['id']}.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           icon=":material/download:")
    fichier = st.file_uploader("Fichier rempli", type=["csv", "xlsx"], key=f"import{poste['id']}")
    if not fichier:
        return
    try:
        lignes = importation.lire(fichier.getvalue(), fichier.name, poste,
                                  [c["nom"] for c in base.candidats(poste["id"])])
    except Exception as erreur:  # fichier illisible
        st.error(f"Fichier illisible : {erreur}")
        return
    valides = [l for l in lignes if not l["erreurs"]]
    tableau([{"Ligne": l["ligne"], "Nom": l["nom"] or "—",
                   "Statut": "Prêt" if not l["erreurs"] else "Erreur : " + " ; ".join(l["erreurs"])} for l in lignes])
    st.caption(f"{len(valides)} ligne(s) valide(s) sur {len(lignes)}. Les lignes en erreur ne seront pas importées.")
    if st.button(f"Importer {len(valides)} candidat(s)", type="primary", disabled=not valides):
        for l in valides:
            base.ajouter_candidat(poste["id"], l["nom"], l["donnees"])
        st.session_state["message"] = f"{len(valides)} candidat(s) importé(s)."
        st.rerun()


def resume_competences(c: dict, poste: dict) -> str:
    return " · ".join(f"{n} {'?' if c['competences'].get(n) is None else c['competences'][n]}"
                      for n in poste["competences"])


def nb_inconnues(c: dict, poste: dict) -> int:
    valeurs = [c["competences"].get(n) for n in poste["competences"]] + list(c["entretien"].values())
    valeurs += [c.get("annees_experience"), c.get("niveau_etudes"), c.get("domaine_etudes") or None]
    return sum(v is None for v in valeurs)


def fiche_candidat(c: dict, poste: dict):
    with st.container(border=True):
        st.markdown(f"### {c['nom']}")
        st.caption(f"Candidat au poste « {poste['titre']} »")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Compétences**")
            for n, exigence in poste["competences"].items():
                niveau = c["competences"].get(n)
                if niveau is None:
                    st.markdown(f"- {n} : non renseigné")
                else:
                    etat = ("au niveau" if niveau >= exigence["niveau"] else
                            "insuffisant, obligatoire" if exigence["obligatoire"] else "insuffisant")
                    st.markdown(f"- {n} : {niveau}/5, requis {exigence['niveau']} ({etat})")
        with c2:
            st.markdown("**Parcours**")
            themes = [t for p in c.get("projets", []) for t in p.get("themes", [])]
            etudes = INCONNU if c.get("niveau_etudes") is None else f"Bac+{c['niveau_etudes']}"
            st.markdown(f"- {valeur(c.get('annees_experience'), ' an(s)')} d'expérience\n"
                        f"- Projets : {', '.join(themes) or '—'}\n"
                        f"- {etudes} en {c.get('domaine_etudes') or 'domaine non renseigné'}\n"
                        f"- Certifications : {', '.join(c.get('certifications', [])) or '—'}")
        with c3:
            st.markdown("**Entretien**")
            for q, v in c["entretien"].items():
                st.markdown(f"- {QUALITES[q]} : {valeur(v)}")
        actions = st.columns([1, 1, 3])
        if actions[0].button("Modifier", key=f"mc{c['id']}", icon=":material/edit:"):
            dialogue_modifier_candidat(poste, c)
        bouton_supprimer("Supprimer", f"sc{c['id']}", lambda: base.supprimer("candidats", c["id"]), actions[1])


def page_candidats():
    st.header("Candidats")
    if not base.postes():
        st.info("Créez d'abord un poste (ou chargez la démonstration) dans la page « Postes ».")
        return
    choisi = st.session_state.pop("poste_choisi", None)  # venant du bouton « Voir les candidats »
    if choisi is not None:
        st.session_state["cat_candidats"] = "Toutes"
    haut = st.columns([2, 3, 2], vertical_alignment="bottom")
    categorie = filtre_categorie("cat_candidats", haut[0])
    options = [None] + base.postes(categorie)
    if choisi is not None:
        st.session_state["poste_candidats"] = next((p for p in options if p and p["id"] == choisi), None)
    poste = haut[1].selectbox("Poste", options, key="poste_candidats", format_func=lambda p: (
        "Tous les postes" if p is None else f"{p['titre']} (n° {p['id']})"))
    recherche = haut[2].text_input("Rechercher", placeholder="Nom", key="rech_candidats")
    boutons = st.container(horizontal=True)  # les boutons passent à la ligne au lieu d'être coupés
    aide = None if poste else "Choisissez d'abord un poste."
    if boutons.button("Depuis un CV (PDF)", type="primary", icon=":material/description:",
                        disabled=poste is None, help=aide or "Préremplir le formulaire à partir d'un CV"):
        dialogue_cv(poste)
    if boutons.button("Saisie manuelle", icon=":material/person_add:", disabled=poste is None, help=aide):
        dialogue_nouveau_candidat(poste)
    if boutons.button("Fichier CSV / Excel", icon=":material/upload_file:", disabled=poste is None,
                       help=aide or "Importer des candidats depuis un fichier CSV ou Excel"):
        dialogue_import(poste)

    postes = [poste] if poste else base.postes(categorie)
    elements = [(c, p) for p in postes for c in base.candidats(p["id"]) if simple(recherche) in simple(c["nom"])]
    if not elements:
        st.info("Aucun candidat pour cette sélection.")
    else:
        lignes = []
        for c, p in elements:
            ligne = {"Nom": c["nom"]}
            if poste is None:
                ligne["Poste"] = p["titre"]
            entretien = [v for v in c["entretien"].values() if v is not None]
            ligne.update({
                "Compétences": resume_competences(c, p),
                "Expérience": valeur(c.get("annees_experience"), " an(s)"),
                "Études": INCONNU if c.get("niveau_etudes") is None else f"Bac+{c['niveau_etudes']}",
                "Domaine": c.get("domaine_etudes") or "—",
                "Entretien (moy.)": f"{sum(entretien) / len(entretien):.1f}/5" if entretien else "—",
                "Infos manquantes": nb_inconnues(c, p),
            })
            lignes.append(ligne)
        rang = choisir_ligne(lignes, f"tab_cand_{categorie}_{poste and poste['id']}_{recherche}", 360,
                             "Cliquez sur une ligne pour voir le profil, le modifier ou le supprimer.")
        if rang is not None:
            fiche_candidat(*elements[rang])

    if poste:
        with st.expander("Ajouter des candidats aléatoires"):
            gauche, droite = st.columns([1, 2], vertical_alignment="bottom")
            nombre = gauche.number_input("Nombre", 1, 30, 5, key=f"na{poste['id']}")
            if droite.button("Ajouter", key=f"ba{poste['id']}"):
                demonstration.ajouter_candidats_aleatoires(poste["id"], int(nombre), random.Random())
                st.rerun()


# ---------------------------------------------------------------------------
# Évaluation
# ---------------------------------------------------------------------------

DELAI_SESSION = 90  # secondes


def lancer_en_direct(poste: dict, identifiants: list, noms: dict) -> int | None:
    """Lance la session dans un processus séparé et affiche chaque étape au fil de l'eau.
    Renvoie le numéro de la session enregistrée, ou None en cas d'échec."""
    commande = [sys.executable, str(RACINE / "lancer_session.py"), str(poste["id"]), *identifiants]
    processus = subprocess.Popen(commande, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 encoding="utf-8", errors="replace", cwd=RACINE,
                                 env={**os.environ, "PYTHONIOENCODING": "utf-8",
                                      "BASE_RECRUTEMENT": str(base.chemin_base())})
    depasse = threading.Event()

    def arreter():
        depasse.set()
        processus.kill()

    minuterie = threading.Timer(DELAI_SESSION, arreter)
    minuterie.start()
    autres = []
    with st.status("Les agents évaluent, négocient et votent…", expanded=True) as etat:
        try:
            for ligne in processus.stdout:
                ligne = ligne.rstrip()
                if ligne.startswith("PROGRES "):
                    etape = json.loads(ligne[len("PROGRES "):])
                    st.markdown(phrase_progres(etape, noms))
                    if etape["etape"] in ("propositions", "cloture"):
                        etat.update(label=f"Tour {etape['tour']} en cours…" if etape["etape"] == "propositions"
                                    else "Vote en cours…")
                elif ligne:
                    autres.append(ligne)
            processus.wait()
        finally:
            minuterie.cancel()
        if processus.returncode == 0 and autres and autres[-1].isdigit():
            etat.update(label="Session terminée", state="complete", expanded=False)
            return int(autres[-1])
        etat.update(label="La session a échoué", state="error", expanded=True)
    if depasse.is_set():
        st.error(f"La session a dépassé le délai autorisé ({DELAI_SESSION} s).")
    st.code("\n".join(autres)[-2000:] or "aucun message")
    return None


def page_evaluation():
    st.header("Lancer une évaluation collective")
    if not base.postes():
        st.info("Créez d'abord un poste (ou chargez la démonstration) dans la page « Postes ».")
        return
    haut = st.columns([1, 2])
    categorie = filtre_categorie("cat_evaluation", haut[0])
    postes = base.postes(categorie)
    if not postes:
        st.info("Aucun poste dans cette catégorie.")
        return
    poste = haut[1].selectbox("Poste", postes, format_func=lambda p: f"{p['titre']} (n° {p['id']})")
    inscrits = base.candidats(poste["id"])
    tous = st.toggle(f"Comparer les {len(inscrits)} candidats du poste", value=True, key=f"tous{poste['id']}")
    if tous:
        retenus = inscrits
    else:
        noms = {c["id"]: c["nom"] for c in inscrits}
        choisis = st.multiselect("Candidats à comparer", list(noms), format_func=noms.get, key=f"sel{poste['id']}",
                                 placeholder="Choisissez des candidats")
        retenus = [c for c in inscrits if c["id"] in choisis]
    nombre = len(retenus)
    if nombre < 2:
        st.info("Sélectionnez au moins deux candidats.")
    if st.button(f"Démarrer les agents ({nombre} candidats)", type="primary", disabled=nombre < 2,
                 icon=":material/play_arrow:"):
        identifiants = [] if tous else [str(c["id"]) for c in retenus]
        session_id = lancer_en_direct(poste, identifiants, {f"C{c['id']}": c["nom"] for c in retenus})
        if session_id is None:
            return
        st.session_state["derniere"] = session_id
        st.session_state["vient_de_finir"] = True
    if st.session_state.pop("vient_de_finir", False):
        st.success(f"Session n° {st.session_state['derniere']} terminée.")
        st.page_link(PAGES["resultats"], label="Voir les résultats", icon=":material/arrow_forward:",
                     query_params=adresse())


# ---------------------------------------------------------------------------
# Résultats
# ---------------------------------------------------------------------------

def graphique(series: dict, noms: dict, titre: str):
    figure = go.Figure([go.Bar(name=n, x=[noms[c] for c in noms], y=[v[c] for c in noms]) for n, v in series.items()])
    st.markdown(f"**{titre}**")
    figure.update_layout(barmode="group", yaxis_title="Note sur 100", yaxis_range=[0, 105],
                         height=420, margin={"t": 60, "b": 20}, xaxis={"automargin": True, "tickangle": -45},
                         legend={"orientation": "h", "y": 1.02, "yanchor": "bottom"})
    st.plotly_chart(figure)


def statut(c, exclus, consensus=None) -> str:
    if consensus is not None and c == consensus:
        return "Accord unanime"
    return "Écarté" if c in exclus else "Admissible"


def premiere_bloquante(journal, candidat) -> str:
    for c, a, texte, g in arguments_entendus(journal):
        if c == candidat and g == "bloquante":
            return f"{COURTS[a]} : {texte}"
    return "réserve bloquante"


def en_bref(s, methode, final, votes, noms, poids, exclus) -> list:
    """Les quelques phrases qui résument le résultat."""
    gagnant = final[0][0]
    lignes = []
    if gagnant in exclus:
        lignes.append("**Aucun candidat ne satisfait tous les critères obligatoires.**")
    elif s["consensus"]:
        lignes.append(f"**Accord unanime au tour {s['tours']}** : les quatre agents ont accepté "
                      f"**{noms[s['consensus']]}**.")
    else:
        lignes.append(f"**Pas d'accord unanime** après {s['tours']} tours : la "
                      f"{METHODES[methode][0].lower()} désigne **{noms[gagnant]}**.")
    suivants = [c for c, _ in final[1:] if c not in exclus]
    if suivants and gagnant not in exclus:
        lignes.append(f"Ensuite : {', '.join(noms[c] for c in suivants[:2])}.")
    if len(exclus) > 3:
        lignes.append(f"{len(exclus)} candidats écartés par une réserve bloquante "
                      "(détail : onglet « Pourquoi ce résultat ? »).")
    elif exclus:
        lignes.append("Écarté(s) : " + " ; ".join(f"{noms[c]} ({premiere_bloquante(s['journal'], c)})"
                                                   for c in exclus) + ".")
    avant = classer(methode, s["initiales"], poids, exclus)[0][0]
    if avant != gagnant:
        lignes.append(f"Sans négociation, cette méthode aurait retenu **{noms[avant]}**.")
    return lignes


def onglet_classement(s, final, votes, noms, poids, exclus):
    tableau([{"Rang": i, "Candidat": noms[c], "Score": f"{sc:g}",
               "Statut": statut(c, exclus, s["consensus"])}
              for i, (c, sc) in enumerate(final, 1)])
    if s["consensus"]:
        meilleur = max((sc for c, sc in final if c not in exclus), default=None)
        texte = "Le candidat accepté par les quatre agents passe en tête ; la méthode choisie classe les autres."
        if dict(final)[s["consensus"]] < meilleur:
            texte += (" Son score est plus bas que celui d'un autre candidat admissible : la négociation a préféré "
                      "un profil acceptable pour tous à celui qui a le meilleur score.")
        st.info(texte)
    gauche, droite, _ = st.columns([1, 1, 2])
    gauche.download_button("Classement (CSV)", key=f"csv{s['id']}", icon=":material/download:",
                           data=export_csv(final, noms, exclus, votes, vote_pondere(votes, poids)).encode("utf-8-sig"),
                           file_name=f"classement_session_{s['id']}.csv", mime="text/csv")
    droite.download_button("Session complète (JSON)", key=f"json{s['id']}", icon=":material/download:",
                           data=json.dumps({**s, "decisions": base.decisions(s["id"])}, ensure_ascii=False, indent=2),
                           file_name=f"session_{s['id']}.json", mime="application/json")
    with st.expander("Comparer les méthodes, avec et sans négociation"):
        tableau([{"Méthode": libelle,
                   "Sans négociation": noms[classer(m, s["initiales"], poids, exclus)[0][0]],
                   "Avec négociation": noms[classer(m, votes, poids, exclus, s["consensus"])[0][0]]}
                  for m, (libelle, _) in METHODES.items()])


def texte_reserves(reserves, noms) -> str:
    return "  \n".join(f"{noms[c]} : {t} ({g})" for c, t, g in reserves) or "—"


def onglet_negociation(s, noms):
    st.caption("Gravité des réserves, de la plus faible à la plus forte : mineure, majeure, bloquante.")
    with st.expander("Étape 0 · Évaluations indépendantes (avant tout échange)"):
        tableau([{"Candidat": noms[c], **{court(a): f"{s['initiales'][a][c]:g}" for a in AGENTS}} for c in noms])

    for r in resume_tours(s["journal"]):
        with st.container(border=True):
            if r["cloture"]:
                st.markdown("#### Clôture et vote")
                st.caption("Chaque agent publie ses dernières réserves puis vote avec la note de son domaine.")
                tableau([{"Agent": court(a),
                           "Bulletin (du meilleur au moins bon)": " > ".join(
                               f"{noms[c]} ({v:g})" for c, v in sorted(b.get("votes", b["opinions"]).items(),
                                                                       key=lambda x: -x[1])),
                           "Veto sur": ", ".join(noms[c] for c in b["veto"]) or "—"}
                          for a, b in sorted(r["bulletins"].items())])
            else:
                titre, badge = st.columns([3, 2], vertical_alignment="center")
                titre.markdown(f"#### Tour {r['tour']}")
                with badge:
                    if r["consensus"]:
                        st.badge(f"Accord sur {noms[r['consensus']]}", icon=":material/check_circle:", color="green")
                    else:
                        st.badge("Pas d'accord unanime", icon=":material/sync_problem:", color="orange")
                lignes = []
                for a in AGENTS:
                    position = r["positions"].get(a, {"avis": {}, "preference": None})
                    candidat, opinion = r["propositions"].get(a, (None, 0))
                    contre = position["preference"]
                    lignes.append({
                        "Agent": court(a),
                        "Propose": f"{noms[candidat]} ({opinion:g})" if candidat else "—",
                        "Réserves annoncées": texte_reserves(r["reserves"].get(a, []), noms),
                        "Accepte": ", ".join(noms[c] for c, ok in position["avis"].items() if ok) or "—",
                        "Refuse": ", ".join(noms[c] for c, ok in position["avis"].items() if not ok) or "—",
                        "Contre-proposition": noms[contre] if contre and not position["avis"].get(contre) else "—",
                    })
                tableau(lignes)
            with st.expander("Messages complets"):
                for m in journal_ordonne([m for m in s["journal"] if m["tour"] == r["tour"]]):
                    with st.chat_message(nom_agent(m["auteur"]), avatar=ICONES[m["auteur"]]):
                        st.markdown(f"**{nom_agent(m['auteur'])}** · `{m['performative']}`  \n{phrase(m, noms)}")


def onglet_explication(s, gagnant, votes, noms, poids, exclus):
    st.markdown("#### Score par critère")
    st.caption("Vote de chaque agent (note de son domaine, sur 100) et poids fixés pour le poste.")
    ponderes = vote_pondere(votes, poids)
    colonnes = {f"{court(a)} ×{poids[a]}": a for a in AGENTS}
    lignes = [{"Candidat": noms[c], "Statut": statut(c, exclus, s["consensus"]), **{t: votes[a][c] for t, a in colonnes.items()},
               "Score pondéré": ponderes[c]} for c, _ in classer("pondere", votes, poids, exclus)]
    barre = {t: st.column_config.ProgressColumn(t, min_value=0, max_value=100, format="%.0f")
             for t in [*colonnes, "Score pondéré"]}
    if sur_telephone():
        tableau([{**l, **{t: f"{l[t]:.0f}/100" for t in barre}} for l in lignes])
    else:
        st.dataframe(lignes, hide_index=True, width="stretch", column_config=barre)

    st.markdown("#### Analyser un candidat")
    autres = [c for c in noms if c != gagnant] or list(noms)
    cible = st.selectbox("Candidat", autres, format_func=noms.get, key=f"cible{s['id']}")
    gauche, droite = st.columns(2)
    with gauche, st.container(border=True):
        st.markdown("**Ce qui le pénalise**")
        reserves = [(a, t, g) for c, a, t, g in arguments_entendus(s["journal"]) if c == cible]
        for a, texte, g in sorted(reserves, key=lambda x: -GRAVITES.index(x[2])):
            st.markdown(f"- **{COURTS[a]}** : {texte} ({g})")
        if not reserves:
            st.markdown("Aucune réserve.")
    with droite, st.container(border=True):
        st.markdown("**Pour passer en tête du vote pondéré**")
        if cible in exclus:
            st.markdown("Il faut d'abord lever ses réserves bloquantes : il est écarté quel que soit son score.")
        if s["consensus"] and cible != s["consensus"]:
            st.caption(f"Le consensus sur {noms[s['consensus']]} prime sur le vote ; calcul fait sans consensus.")
        ecarts = ecarts_pour_gagner(votes, poids, cible, exclus)
        if all(e == 0 for e in ecarts.values()):
            st.markdown("Il a déjà le meilleur score pondéré parmi les admissibles.")
        else:
            st.caption("Points à gagner auprès d'un seul agent (les autres notes inchangées) :")
            for a in AGENTS:
                texte = ("impossible avec ce seul critère" if ecarts[a] is None else
                         f"**+{ecarts[a]:g}** ({votes[a][cible]:g} → {votes[a][cible] + ecarts[a]:g})")
                st.markdown(f"- {court(a)} : {texte}")

    with st.expander("Tous les arguments échangés"):
        st.caption("Les arguments font évoluer les opinions pendant la négociation ; ils ne changent pas les "
                   "votes, pour qu'un même défaut ne soit pas compté plusieurs fois.")
        avant, apres = vote_pondere(s["initiales"], poids), vote_pondere(s["finales"], poids)
        tableau([{"Candidat": noms[c], "Agent": court(a), "Réserve": t, "Gravité": g}
                  for c, a, t, g in arguments_entendus(s["journal"])] or [{"Candidat": "—"}])
        tableau([{"Candidat": noms[c], "Opinion moyenne avant": f"{avant[c]:g}",
                   "Après arguments": f"{apres[c]:g}"} for c in noms])


def profils_session(s) -> tuple:
    """(poste, profils) de la session : instantané enregistré, ou base actuelle pour les anciennes sessions."""
    if "profils" in s and "poste" in s:
        return s["poste"], s["profils"]
    for p in base.postes():
        profils = {f"C{c['id']}": c for c in base.candidats(p["id"])}
        if set(s["noms"]) <= set(profils) and p["titre"] == s["titre"]:
            return p, profils
    return None, None


def onglet_radar(s, final, noms, exclus):
    poste, profils = profils_session(s)
    if poste is None:
        st.info("Profils indisponibles pour cette ancienne session (poste ou candidats supprimés).")
        return
    st.caption("Chaque axe compare le candidat au niveau demandé par le poste : 100 % = au niveau "
               "(pour l'entretien : 4/5), plafonné à 150 %. « ? » : donnée non renseignée (placée à 0).")
    ordre = [c for c, _ in final]
    gauche, droite = st.columns([1, 2])
    cible = gauche.selectbox("Candidat", ordre, format_func=noms.get, key=f"radar{s['id']}")
    autres = droite.multiselect("Comparer avec", [c for c in ordre if c != cible], format_func=noms.get,
                                max_selections=2, key=f"radar_cmp{s['id']}", placeholder="Choisissez jusqu'à deux candidats")
    axes = axes_radar(poste, profils[cible])
    libelles = [a + (" ?" if v is None else "") for a, v in axes]
    figure = go.Figure()
    figure.add_trace(go.Scatterpolar(r=[100] * len(axes) + [100], theta=libelles + libelles[:1], name="Niveau demandé",
                                     line={"dash": "dash", "color": "gray"}, fill=None))
    for c in [cible, *autres]:
        valeurs = [v or 0 for _, v in axes_radar(poste, profils[c])]
        figure.add_trace(go.Scatterpolar(r=valeurs + valeurs[:1], theta=libelles + libelles[:1], name=noms[c],
                                         fill="toself", opacity=0.55 if c == cible else 0.35))
    figure.update_layout(polar={"radialaxis": {"range": [0, 150], "ticksuffix": " %"}}, height=520,
                         margin={"t": 40, "b": 40, "l": 110, "r": 110}, legend={"orientation": "h", "y": -0.1})
    graphe, details = st.columns([3, 2])
    with graphe:
        st.plotly_chart(figure)
    with details, st.container(border=True):
        st.markdown(f"**{noms[cible]}** · {statut(cible, exclus, s["consensus"])}")
        manques = [(a, v) for a, v in axes if v is not None and v < 100]
        forts = [a for a, v in axes if v is not None and v >= 100]
        inconnus = [a for a, v in axes if v is None]
        st.markdown("**Sous le niveau demandé**")
        st.markdown("\n".join(f"- {a} : {v:g} %" for a, v in sorted(manques, key=lambda x: x[1])) or "- aucun")
        st.markdown("**Au niveau ou au-dessus**")
        st.markdown(", ".join(forts) or "aucun")
        if inconnus:
            st.markdown("**Non renseigné** : " + ", ".join(inconnus))


def onglet_avis(s, noms):
    gauche, droite = st.columns(2)
    with gauche:
        graphique({COURTS[a]: v for a, v in s["initiales"].items()}, noms, "Notes indépendantes (votes)")
    with droite:
        graphique({COURTS[a]: v for a, v in s["finales"].items()}, noms, "Opinions après arguments")
    st.markdown("#### Désaccords initiaux")
    ecarts = []
    for c, nom in noms.items():
        valeurs = {a: s["initiales"][a][c] for a in AGENTS}
        haut, bas = max(valeurs, key=valeurs.get), min(valeurs, key=valeurs.get)
        ecart = valeurs[haut] - valeurs[bas]
        ecarts.append({"Candidat": nom, "Écart": f"{ecart:.0f}",
                       "Niveau": "Fort" if ecart >= 30 else "Modéré" if ecart >= 15 else "Faible",
                       "Plus favorable": court(haut), "Plus critique": court(bas)})
    tableau(sorted(ecarts, key=lambda e: -float(e["Écart"])))
    st.markdown("#### Justifications")
    candidat = st.selectbox("Candidat", list(noms), format_func=noms.get, key=f"just{s['id']}")
    for a in AGENTS:
        st.markdown(f"- {court(a)} : {s['justifications'][a][candidat]}")


def onglet_decision(s, methode, gagnant, noms, exclus):
    recommandation = None if gagnant in exclus else gagnant
    historique = base.decisions(s["id"])
    if historique:
        d = historique[0]
        retenu = noms[d["candidat"]] if d["candidat"] else "aucun recrutement"
        ecart = d["candidat"] != d["recommandation"]
        st.success(f"Décision enregistrée le {d['date']} : **{retenu}**"
                   + (" (différente de la recommandation)" if ecart else ""))
        if d["motif"]:
            st.write(f"Motif : {d['motif']}")
        if len(historique) > 1:
            with st.expander(f"Historique ({len(historique)} décisions)"):
                tableau([{"Date": h["date"], "Candidat": noms[h["candidat"]] if h["candidat"] else "aucun",
                           "Méthode": METHODES[h["methode"]][0], "Motif": h["motif"]} for h in historique])
    else:
        st.info("Aucune décision enregistrée pour cette session.")

    st.markdown("#### Enregistrer la décision du recruteur")
    st.caption("Le système recommande ; le recruteur décide. Toute décision est conservée, avec son motif.")
    options = [*noms, None]
    with st.form(f"decision{s['id']}"):
        choix = st.selectbox("Candidat retenu", options, index=options.index(recommandation),
                             format_func=lambda c: "Aucun recrutement" if c is None else noms[c])
        motif = st.text_area("Motif (obligatoire si vous vous écartez de la recommandation)")
        if st.form_submit_button("Enregistrer la décision"):
            if choix != recommandation and not motif.strip():
                st.error("Expliquez pourquoi vous vous écartez de la recommandation.")
            else:
                base.enregistrer_decision(s["id"], choix, motif.strip(), recommandation, methode)
                st.session_state["message"] = "Décision enregistrée."
                st.rerun()


def page_resultats():
    st.header("Résultats")
    historique = base.sessions()
    if not historique:
        st.info("Aucune session pour le moment : lancez-en une depuis la page « Évaluation ».")
        return
    ids = [s["id"] for s in historique]
    index = ids.index(st.session_state["derniere"]) if st.session_state.get("derniere") in ids else 0
    haut = st.columns([3, 2], vertical_alignment="bottom")
    s = haut[0].selectbox("Session", historique, index=index,
                          format_func=lambda s: f"n° {s['id']} · {s['titre']} · {s['date']}")
    methode = haut[1].segmented_control("Méthode de décision", list(METHODES), default="pondere", required=True,
                                        format_func=lambda m: METHODES[m][0].replace("Méthode de ", ""),
                                        key="methode")
    noms, poids, exclus = s["noms"], s["poids"], s["inadmissibles"]
    votes = s.get("votes", s["finales"])  # anciennes sessions : votes = opinions finales
    final = classer(methode, votes, poids, exclus, s["consensus"])
    gagnant = final[0][0]

    # Le résultat en un coup d'œil
    with st.container(border=True):
        gauche, droite = st.columns([3, 1])
        with gauche:
            if gagnant in exclus:
                st.markdown("### Pas de recommandation")
            else:
                st.markdown(f"### Recommandation : {noms[gagnant]}")
            for ligne in en_bref(s, methode, final, votes, noms, poids, exclus):
                st.markdown(ligne)
            decisions = base.decisions(s["id"])
            if decisions:
                d = decisions[0]
                st.badge("Décision du recruteur : " + (noms[d["candidat"]] if d["candidat"] else "aucun recrutement"),
                         icon=":material/gavel:", color="blue")
            else:
                st.badge("Décision du recruteur : en attente (onglet « Décision »)", icon=":material/gavel:",
                         color="gray")
        with droite:
            st.metric("Tours de négociation", s["tours"])
            st.metric("Arguments publiés", len(arguments_entendus(s["journal"])))
        st.caption(f"{s.get('categorie', base.CATEGORIE_DEFAUT)} · {len(noms)} candidat(s) comparé(s) · "
                   "outil d'aide à la décision : la décision finale appartient au recruteur.")

    bouton_supprimer("Supprimer cette session", f"ss{s['id']}", lambda: base.supprimer("sessions", s["id"]))

    onglets = st.tabs(["Classement", "Pourquoi ce résultat ?", "Profil et poste", "Négociation",
                       "Avis des agents", "Et si ?", "Décision"])
    with onglets[0]:
        onglet_classement(s, final, votes, noms, poids, exclus)
    with onglets[1]:
        onglet_explication(s, gagnant, votes, noms, poids, exclus)
    with onglets[2]:
        onglet_radar(s, final, noms, exclus)
    with onglets[3]:
        onglet_negociation(s, noms)
    with onglets[4]:
        onglet_avis(s, noms)
    with onglets[5]:
        st.caption("Que donnerait le vote pondéré avec d'autres priorités ? Les agents ne sont pas relancés"
                   + (" et l'accord unanime n'est pas prioritaire ici." if s["consensus"] else "."))
        colonnes = st.columns(4)
        essai = {a: colonnes[i].slider(court(a), 1, 5, int(poids[a]), key=f"s{s['id']}{a}")
                 for i, a in enumerate(AGENTS)}
        essais = classer("pondere", votes, essai, exclus)
        premier = essais[0][0]
        if premier in exclus:
            st.info("Tous les candidats sont écartés : les priorités n'y changent rien.")
        elif premier == gagnant:
            st.info(f"Avec ces priorités, le vote donne aussi **{noms[premier]}**.")
        else:
            st.info(f"Avec ces priorités, le vote seul donnerait **{noms[premier]}** "
                    f"au lieu de {noms[gagnant]}.")
        tableau([{"Rang": i, "Candidat": noms[c], "Score": f"{sc:g}", "Statut": statut(c, exclus, s["consensus"])}
                  for i, (c, sc) in enumerate(essais, 1)])
    with onglets[6]:
        onglet_decision(s, methode, gagnant, noms, exclus)


# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Décision collective", page_icon=":material/how_to_vote:", layout="wide")
try:  # réglages de l'IA : « Secrets » de l'hébergeur ou .streamlit/secrets.toml
    for cle in ("IA_URL", "IA_MODELE", "IA_CLE", "IA_SECOURS"):
        if cle in st.secrets:
            os.environ[cle] = str(st.secrets[cle])
except FileNotFoundError:
    pass  # aucun secret : lecture par règles
# En ligne, chaque visiteur a ses propres données ; l'adresse permet de les retrouver
if "espace" not in st.session_state:
    demande = st.query_params.get("espace")
    st.session_state["espace"] = (None if not espaces.heberge(st.context.url) else
                                  demande if espaces.valide(demande) else espaces.nouvel_identifiant())
    espaces.nettoyer()


def base_du_visiteur():
    espace = st.session_state.get("espace")
    return espaces.chemin(espace) if espace else None


base.base_du_visiteur = base_du_visiteur
if base.meta("demo_initiale") is None:  # premier lancement : de quoi tester tout de suite
    if not base.postes():
        demonstration.charger_tout(graine=2034)
    base.definir_meta("demo_initiale", "1")

PAGES.update({
    "postes": st.Page(page_postes, title="Postes", icon=":material/work:", url_path="postes"),
    "candidats": st.Page(page_candidats, title="Candidats", icon=":material/group:", url_path="candidats"),
    "evaluation": st.Page(page_evaluation, title="Évaluation", icon=":material/smart_toy:", url_path="evaluation"),
    "resultats": st.Page(page_resultats, title="Résultats", icon=":material/insights:", url_path="resultats"),
})
accueil = st.Page(lambda: st.switch_page(PAGES["postes"], query_params=adresse()), title="Accueil", default=True,
                  visibility="hidden", url_path="accueil")  # « / » mène à /postes, qui reste ainsi un lien valable
navigation = st.navigation([accueil, *PAGES.values()], position="hidden")
if "message" in st.session_state:
    st.toast(st.session_state.pop("message"), icon=":material/check:")
navigation.run()
with st.sidebar:
    for titre, noms_pages in (("1 · Préparer", ("postes", "candidats")), ("2 · Décider", ("evaluation", "resultats"))):
        st.caption(titre)
        for nom_page in noms_pages:
            st.page_link(PAGES[nom_page], query_params=adresse(), width="stretch")
    st.divider()
    st.markdown("### Décision collective")
    st.caption("Système multi-agents d'aide au recrutement")
    tous_postes = base.postes()
    c1, c2, c3 = st.columns(3)
    c1.metric("Postes", len(tous_postes))
    c2.metric("Candidats", sum(len(base.candidats(p["id"])) for p in tous_postes))
    c3.metric("Sessions", len(base.sessions()))
    if st.session_state["espace"]:
        st.caption("Vos données sont séparées de celles des autres visiteurs. Gardez l'adresse de cette page "
                   "pour les retrouver.")
    st.caption("Outil d'aide à la décision. Utilisez des données fictives.")
if navigation != accueil and adresse() and "espace" not in st.query_params:  # arrivée directe sur une page
    st.query_params["espace"] = st.session_state["espace"]
