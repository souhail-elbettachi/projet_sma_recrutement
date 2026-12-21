"""Interface graphique :  streamlit run app.py"""

import random
import subprocess
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from recrutement import base, demonstration
from recrutement.evaluation import AGENTS, QUALITES
from recrutement.presentation import arguments_entendus, journal_ordonne, nom_agent, phrase
from recrutement.vote import METHODES, classer, vote_pondere

RACINE = Path(__file__).parent
ICONES = {"technique": "💻", "experience": "🧰", "formation": "🎓", "comportemental": "🤝", "coordinateur": "🧭"}


def liste(texte: str) -> list:
    return [x.strip() for x in texte.split(",") if x.strip()]


def filtre_categorie(cle: str):
    """Liste déroulante des catégories qui ont des postes ; renvoie None pour « Toutes »."""
    choix = st.selectbox("Catégorie", ["Toutes"] + base.categories_presentes(), key=cle)
    return None if choix == "Toutes" else choix


def page_postes():
    st.header("Postes à pourvoir")
    with st.expander("Données de démonstration"):
        st.caption("Le scénario pédagogique est écrit pour provoquer des désaccords. "
                   "Les données aléatoires servent à tester vite : une graine donne toujours les mêmes données.")
        if st.button("Charger le scénario pédagogique (4 candidats)"):
            demonstration.charger()
            st.success("Poste et candidats fictifs ajoutés.")
        gauche, droite = st.columns(2)
        nombre = gauche.number_input("Candidats par poste", 2, 30, 8)
        graine = droite.number_input("Graine (0 = au hasard)", 0, 99999, 0)
        if st.button("Générer des postes et des candidats aléatoires"):
            ids = demonstration.charger_aleatoire(int(nombre), int(graine) or None)
            st.success(f"{len(ids)} postes ajoutés, avec {int(nombre)} candidats fictifs chacun.")
    categorie = filtre_categorie("cat_postes")
    for p in base.postes(categorie):
        with st.expander(f"{p['titre']} · {p['categorie']}"):
            st.write("**Compétences :** " + ", ".join(
                f"{n} (niveau {e['niveau']}{', obligatoire' if e['obligatoire'] else ''})"
                for n, e in p["competences"].items()))
            st.write(f"**Expérience minimale :** {p['experience_min']:g} an(s) · **Études :** Bac+{p['niveau_etudes']}")
            st.write("**Poids des agents :** " + ", ".join(f"{AGENTS[a]} : {v}" for a, v in p["poids"].items()))
            if st.button("Supprimer ce poste et ses candidats", key=f"sp{p['id']}"):
                base.supprimer("postes", p["id"])
                st.rerun()

    st.subheader("Ajouter un poste")
    with st.form("poste", clear_on_submit=False):
        titre = st.text_input("Intitulé du poste")
        categorie_poste = st.selectbox("Catégorie du poste", base.CATEGORIES)
        st.caption("Compétences techniques (laissez vides les lignes inutiles)")
        lignes = []
        for i in range(6):
            nom_c, niveau_c, oblig_c = st.columns([3, 2, 1], vertical_alignment="bottom")
            lignes.append((nom_c.text_input(f"Compétence {i + 1}", key=f"nc{i}"),
                           niveau_c.number_input(f"Niveau requis {i + 1}", 1, 5, 3, key=f"nv{i}"),
                           oblig_c.checkbox("Obligatoire", key=f"ob{i}")))
        experience = st.number_input("Années d'expérience minimales", 0.0, 30.0, 2.0, 0.5)
        themes = st.text_input("Thèmes de projets recherchés (séparés par des virgules)")
        niveau = st.slider("Niveau d'études minimal (Bac+)", 1, 8, 3)
        domaines = st.text_input("Domaines de formation acceptés (séparés par des virgules)")
        st.caption("Importance des qualités comportementales (1 à 3)")
        qualites = {c: st.slider(n, 1, 3, 2, key=f"q{c}") for c, n in QUALITES.items()}
        st.caption("Poids de chaque agent dans le vote pondéré")
        poids = {a: st.slider(n, 1, 5, 2, key=f"w{a}") for a, n in AGENTS.items()}
        if st.form_submit_button("Enregistrer le poste"):
            competences = {n.strip(): {"niveau": int(v), "obligatoire": o} for n, v, o in lignes if n.strip()}
            if not titre.strip() or not competences:
                st.error("Indiquez un intitulé et au moins une compétence.")
            else:
                base.ajouter_poste(titre.strip(), {
                    "categorie": categorie_poste, "competences": competences, "experience_min": experience, "themes_projets": liste(themes),
                    "niveau_etudes": niveau, "domaines_formation": liste(domaines),
                    "qualites": qualites, "poids": poids})
                st.success("Poste enregistré.")
                st.rerun()


def choisir_poste(categorie=None):
    postes = base.postes(categorie)
    if not postes:
        st.info("Aucun poste dans cette catégorie." if categorie else
                "Créez d'abord un poste (ou chargez la démonstration) dans la page « Postes ».")
        return None
    return st.selectbox("Poste", postes, format_func=lambda p: f"{p['titre']} (n° {p['id']})")


def afficher_candidat(c: dict):
    with st.expander(c["nom"]):
        st.write("**Compétences :** " + ", ".join(f"{n} {v}/5" for n, v in c["competences"].items()))
        st.write(f"**Expérience :** {c['annees_experience']:g} an(s) · **Études :** Bac+{c['niveau_etudes']} "
                 f"{c['domaine_etudes']}")
        st.write("**Entretien :** " + ", ".join(f"{QUALITES[k]} {v}/5" for k, v in c["entretien"].items()))
        if st.button("Supprimer", key=f"sc{c['id']}"):
            base.supprimer("candidats", c["id"])
            st.rerun()


def page_candidats():
    st.header("Candidats")
    if not base.postes():
        st.info("Créez d'abord un poste (ou chargez la démonstration) dans la page « Postes ».")
        return
    gauche, droite = st.columns(2)
    with gauche:
        categorie = filtre_categorie("cat_candidats")
    with droite:
        poste = st.selectbox("Poste", [None] + base.postes(categorie), format_func=lambda p: (
            "Tous les postes" + (f" · {categorie}" if categorie else "") if p is None
            else f"{p['titre']} (n° {p['id']})"))
    for p in ([poste] if poste else base.postes(categorie)):
        liste_candidats = base.candidats(p["id"])
        st.subheader(f"{p['titre']} · {p['categorie']} ({len(liste_candidats)} candidat(s))")
        for c in liste_candidats:
            afficher_candidat(c)
    if not poste:
        st.info("Choisissez un poste précis pour ajouter des candidats.")
        return

    nombre = st.number_input("Nombre de candidats aléatoires à ajouter", 1, 30, 5, key=f"na{poste['id']}")
    if st.button("Ajouter des candidats aléatoires", key=f"ba{poste['id']}"):
        demonstration.ajouter_candidats_aleatoires(poste["id"], int(nombre), random.Random())
        st.rerun()

    st.subheader("Ajouter un candidat")
    with st.form("candidat", clear_on_submit=True):
        nom = st.text_input("Nom ou pseudonyme (jamais transmis aux agents)")
        st.caption("Niveau pour chaque compétence du poste (0 à 5)")
        competences = {n: st.slider(n, 0, 5, 0, key=f"c{poste['id']}{n}") for n in poste["competences"]}
        annees = st.number_input("Années d'expérience", 0.0, 50.0, 0.0, 0.5)
        themes = st.text_input("Thèmes des projets réalisés (séparés par des virgules)")
        niveau = st.slider("Niveau d'études (Bac+)", 0, 8, 3)
        domaine = st.text_input("Domaine de formation")
        certifications = st.text_input("Certifications (séparées par des virgules)")
        st.caption("Grille d'entretien structuré, remplie par le recruteur (1 à 5)")
        entretien = {c: st.slider(n, 1, 5, 3, key=f"e{c}") for c, n in QUALITES.items()}
        if st.form_submit_button("Enregistrer le candidat"):
            if not nom.strip():
                st.error("Indiquez un nom ou un pseudonyme.")
            else:
                base.ajouter_candidat(poste["id"], nom.strip(), {
                    "competences": competences, "annees_experience": annees,
                    "projets": [{"titre": "Projets", "themes": liste(themes)}], "niveau_etudes": niveau,
                    "domaine_etudes": domaine.strip(), "certifications": liste(certifications),
                    "entretien": entretien})
                st.rerun()


def page_evaluation():
    st.header("Lancer une évaluation collective")
    if not base.postes():
        st.info("Créez d'abord un poste (ou chargez la démonstration) dans la page « Postes ».")
        return
    poste = choisir_poste(filtre_categorie("cat_evaluation"))
    if not poste:
        return
    inscrits = base.candidats(poste["id"])
    st.write(f"{len(inscrits)} candidat(s) enregistré(s) pour ce poste.")
    tous = st.checkbox("Comparer tous les candidats", value=True, key=f"tous{poste['id']}")
    if tous:
        retenus = inscrits
    else:
        noms = {c["id"]: c["nom"] for c in inscrits}
        choisis = st.multiselect("Candidats à comparer", list(noms), format_func=noms.get, key=f"sel{poste['id']}")
        retenus = [c for c in inscrits if c["id"] in choisis]
    nombre = len(retenus)
    st.write(f"{nombre} candidat(s) sélectionné(s).")
    if st.button("Démarrer les agents", type="primary", disabled=nombre < 2):
        with st.spinner("Les agents évaluent, négocient et votent…"):
            try:
                identifiants = [] if tous else [str(c["id"]) for c in retenus]
                execution = subprocess.run(
                    [sys.executable, str(RACINE / "lancer_session.py"), str(poste["id"]), *identifiants],
                    capture_output=True, text=True, timeout=90, cwd=RACINE)
            except subprocess.TimeoutExpired:
                st.error("La session a dépassé le délai autorisé.")
                return
        if execution.returncode:
            st.error("La session a échoué.")
            st.code(execution.stderr[-2000:])
        else:
            st.success("Session terminée. Ouvrez la page « Résultats ».")
            st.session_state["derniere"] = int(execution.stdout.strip().splitlines()[-1])
    if nombre < 2:
        st.info("Sélectionnez au moins deux candidats.")


def graphique(series: dict, noms: dict, titre: str):
    figure = go.Figure([go.Bar(name=n, x=[noms[c] for c in noms], y=[v[c] for c in noms]) for n, v in series.items()])
    figure.update_layout(title=titre, barmode="group", yaxis_title="Note sur 100", yaxis_range=[0, 105])
    st.plotly_chart(figure)


def tableau_classement(classement, noms, inadmissibles):
    st.table([{"Rang": i, "Candidat": noms[c], "Score": f"{s:g}",
               "Statut": "Critère obligatoire non satisfait" if c in inadmissibles else "Admissible"}
              for i, (c, s) in enumerate(classement, 1)])


def page_resultats():
    st.header("Résultats")
    historique = base.sessions()
    if not historique:
        st.info("Aucune session pour le moment.")
        return
    ids = [s["id"] for s in historique]
    index = ids.index(st.session_state["derniere"]) if st.session_state.get("derniere") in ids else 0
    s = st.selectbox("Session", historique, index=index,
                     format_func=lambda s: f"n° {s['id']} · {s['titre']} · {s['date']}")
    noms, poids, exclus = s["noms"], s["poids"], s["inadmissibles"]
    st.caption(f"Catégorie : {s.get('categorie', base.CATEGORIE_DEFAUT)} · {len(noms)} candidat(s) comparé(s)")
    methode = st.radio("Méthode de décision", list(METHODES), format_func=lambda m: METHODES[m][0], horizontal=True)
    final = classer(methode, s["finales"], poids, exclus, s["consensus"])
    gagnant = final[0][0]

    if gagnant in exclus:
        st.warning("Aucun candidat ne satisfait tous les critères obligatoires.")
    else:
        st.success(f"Recommandation : **{noms[gagnant]}**. La décision finale appartient au recruteur.")
    colonnes = st.columns(3)
    colonnes[0].metric("Tours de négociation", s["tours"])
    colonnes[1].metric("Consensus", "Oui" if s["consensus"] else "Non")
    colonnes[2].metric("Arguments publiés", len(arguments_entendus(s["journal"])))

    onglets = st.tabs(["Classement", "Avis et désaccords", "Négociation", "Explication", "Et si ?"])

    with onglets[0]:
        tableau_classement(final, noms, exclus)
        if s["consensus"]:
            st.caption("Le candidat du consensus est placé en tête ; la méthode départage les autres.")
        st.subheader("Comparaison des méthodes, avec et sans négociation")
        st.table([{"Méthode": libelle,
                   "Sans négociation": noms[classer(m, s["initiales"], poids, exclus)[0][0]],
                   "Avec négociation": noms[classer(m, s["finales"], poids, exclus, s["consensus"])[0][0]]}
                  for m, (libelle, _) in METHODES.items()])

    with onglets[1]:
        graphique({AGENTS[a]: v for a, v in s["initiales"].items()}, noms, "Notes indépendantes (avant échanges)")
        graphique({AGENTS[a]: v for a, v in s["finales"].items()}, noms, "Opinions finales (après arguments)")
        st.subheader("Désaccords initiaux")
        ecarts = []
        for c, nom in noms.items():
            valeurs = {a: s["initiales"][a][c] for a in AGENTS}
            haut, bas = max(valeurs, key=valeurs.get), min(valeurs, key=valeurs.get)
            ecart = valeurs[haut] - valeurs[bas]
            ecarts.append({"Candidat": nom, "Écart": round(ecart, 1),
                           "Plus favorable": AGENTS[haut], "Plus critique": AGENTS[bas],
                           "Niveau": "Fort" if ecart >= 30 else "Modéré" if ecart >= 15 else "Faible"})
        st.table(sorted(ecarts, key=lambda e: -e["Écart"]))
        candidat = st.selectbox("Détail des justifications", list(noms), format_func=noms.get)
        for a in AGENTS:
            st.write(f"{ICONES[a]} **{AGENTS[a]}** : {s['justifications'][a][candidat]}")

    with onglets[2]:
        tour = None
        for m in journal_ordonne(s["journal"]):
            if m["type"] != "demande" and m["tour"] != tour and m["tour"] > 0:
                tour = m["tour"]
                st.subheader(f"Tour {tour}" if tour <= s["tours"] else "Clôture et vote")
            with st.chat_message(nom_agent(m["auteur"]), avatar=ICONES[m["auteur"]]):
                st.markdown(f"**{nom_agent(m['auteur'])}** · `{m['performative']}`")
                st.markdown(phrase(m, noms))

    with onglets[3]:
        if s["consensus"]:
            st.write(f"Au tour {s['tours']}, les quatre agents ont accepté **{noms[s['consensus']]}**.")
        else:
            st.write(f"Aucun accord unanime après {s['tours']} tours : la {METHODES[methode][0].lower()} tranche.")
        avant = classer(methode, s["initiales"], poids, exclus)[0][0]
        if avant != gagnant:
            st.write(f"Sans négociation, cette méthode aurait retenu **{noms[avant]}**. "
                     f"Les arguments échangés ont conduit à **{noms[gagnant]}**.")
        else:
            st.write("La négociation n'a pas changé le premier du classement pour cette méthode.")
        st.subheader("Arguments publiés")
        for c, nom in noms.items():
            arguments = [(a, t, g) for cand, a, t, g in arguments_entendus(s["journal"]) if cand == c]
            moyenne_avant = vote_pondere(s["initiales"], poids)[c]
            moyenne_apres = vote_pondere(s["finales"], poids)[c]
            st.markdown(f"**{nom}** : moyenne pondérée {moyenne_avant:g} → {moyenne_apres:g}")
            for a, texte, gravite in arguments:
                st.markdown(f"- {AGENTS[a]} : {texte} ({gravite})")
            if not arguments:
                st.markdown("- aucune réserve")

    with onglets[4]:
        st.write("Analyse de sensibilité : modifiez les priorités sans relancer les agents "
                 "(les poids n'interviennent pas dans la négociation).")
        essai = {a: st.slider(AGENTS[a], 1, 5, int(poids[a]), key=f"s{s['id']}{a}") for a in AGENTS}
        tableau_classement(classer("pondere", s["finales"], essai, exclus, s["consensus"]), noms, exclus)


st.set_page_config(page_title="Décision collective", page_icon="🧭", layout="wide")
if base.meta("demo_initiale") is None:  # premier lancement : de quoi tester tout de suite
    if not base.postes():
        demonstration.charger_tout(graine=2026)
    base.definir_meta("demo_initiale", "1")
st.title("Système multi-agents d'aide au recrutement")
PAGES = {"Postes": page_postes, "Candidats": page_candidats, "Évaluation": page_evaluation, "Résultats": page_resultats}
choix = st.sidebar.radio("Menu", list(PAGES))
st.sidebar.caption("Outil d'aide à la décision. Utilisez des données fictives.")
PAGES[choix]()
