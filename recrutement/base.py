"""Persistance SQLite. Les profils sont stockés en JSON."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .validation import valider_candidat, valider_poste

# Catégories de postes (la catégorie sert à filtrer l'affichage ; les agents ne la voient pas).
CATEGORIES = ["Informatique", "Finance", "Marketing", "Ressources humaines", "Ingénierie", "Autre"]
CATEGORIE_DEFAUT = "Autre"

# Champs visibles par chaque agent (cloisonnement des informations).
# Le nom du candidat n'en fait jamais partie.
CHAMPS_POSTE = {
    "technique": ["competences"],
    "experience": ["experience_min", "themes_projets"],
    "formation": ["niveau_etudes", "domaines_formation", "certifications_utiles"],
    "comportemental": ["qualites"],
}
# Valeur d'un champ absent des anciens postes
DEFAUTS_POSTE = {"certifications_utiles": []}
CHAMPS_CANDIDAT = {
    "technique": ["competences"],
    "experience": ["annees_experience", "projets"],
    "formation": ["niveau_etudes", "domaine_etudes", "certifications"],
    "comportemental": ["entretien"],
}


# Fonction qui donne la base du visiteur courant (voir recrutement/espaces.py), ou None.
base_du_visiteur = None


def chemin_base() -> Path:
    chemin = base_du_visiteur() if base_du_visiteur else None
    return chemin or Path(os.environ.get("BASE_RECRUTEMENT", Path(__file__).parent.parent / "recrutement.db"))


@contextmanager
def connexion():
    cnx = sqlite3.connect(chemin_base(), timeout=10)
    cnx.row_factory = sqlite3.Row
    cnx.executescript(
        """
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS postes (id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT NOT NULL, donnees TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS candidats (id INTEGER PRIMARY KEY AUTOINCREMENT,
            poste_id INTEGER NOT NULL REFERENCES postes(id) ON DELETE CASCADE, nom TEXT NOT NULL, donnees TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, titre TEXT NOT NULL,
            date TEXT NOT NULL, resultat TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS meta (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            candidat TEXT, recommandation TEXT, methode TEXT NOT NULL, motif TEXT NOT NULL, date TEXT NOT NULL);
        """
    )
    try:
        with cnx:
            yield cnx
    finally:
        cnx.close()


class DonneesInvalides(ValueError):
    """Profil refusé : `erreurs` contient la liste des problèmes."""

    def __init__(self, erreurs: list):
        super().__init__(" ; ".join(erreurs))
        self.erreurs = erreurs


def _profil(donnees: dict) -> str:
    """JSON du profil, sans les colonnes gérées par la base (id, nom, titre)."""
    return json.dumps({k: v for k, v in donnees.items() if k not in ("id", "nom", "titre")})


def _verifier(titre: str, erreurs: list) -> None:
    if not titre.strip():
        erreurs = ["indiquez un intitulé ou un nom", *erreurs]
    if erreurs:
        raise DonneesInvalides(erreurs)


def _nom_libre(c, poste_id: int, nom: str, sauf: int | None = None) -> None:
    """Deux candidats d'un même poste ne peuvent pas porter le même nom (affichage ambigu)."""
    for r in c.execute("SELECT id, nom FROM candidats WHERE poste_id = ?", (poste_id,)):
        if r["id"] != sauf and r["nom"].strip().lower() == nom.strip().lower():
            raise DonneesInvalides([f"« {nom} » existe déjà pour ce poste"])


def ajouter_poste(titre: str, donnees: dict) -> int:
    _verifier(titre, valider_poste(donnees, CATEGORIES))
    with connexion() as c:
        return c.execute("INSERT INTO postes (titre, donnees) VALUES (?, ?)", (titre, _profil(donnees))).lastrowid


def modifier_poste(poste_id: int, titre: str, donnees: dict) -> None:
    _verifier(titre, valider_poste(donnees, CATEGORIES))
    with connexion() as c:
        c.execute("UPDATE postes SET titre = ?, donnees = ? WHERE id = ?", (titre, _profil(donnees), poste_id))


def ajouter_candidat(poste_id: int, nom: str, donnees: dict) -> int:
    _verifier(nom, valider_candidat(donnees))
    with connexion() as c:
        _nom_libre(c, poste_id, nom)
        requete = "INSERT INTO candidats (poste_id, nom, donnees) VALUES (?, ?, ?)"
        return c.execute(requete, (poste_id, nom, _profil(donnees))).lastrowid


def modifier_candidat(candidat_id: int, nom: str, donnees: dict) -> None:
    _verifier(nom, valider_candidat(donnees))
    with connexion() as c:
        ligne = c.execute("SELECT poste_id FROM candidats WHERE id = ?", (candidat_id,)).fetchone()
        if ligne:
            _nom_libre(c, ligne["poste_id"], nom, sauf=candidat_id)
        c.execute("UPDATE candidats SET nom = ?, donnees = ? WHERE id = ?", (nom, _profil(donnees), candidat_id))


def postes(categorie: str | None = None) -> list:
    """Tous les postes, ou seulement ceux d'une catégorie. Les anciens postes sans catégorie sont « Autre »."""
    with connexion() as c:
        lignes = c.execute("SELECT * FROM postes")
        tous = [{"id": r["id"], "titre": r["titre"], "categorie": CATEGORIE_DEFAUT, **json.loads(r["donnees"])}
                for r in lignes]
    return [p for p in tous if categorie is None or p["categorie"] == categorie]


def poste(poste_id: int) -> dict | None:
    return next((p for p in postes() if p["id"] == poste_id), None)


def categories_presentes() -> list:
    """Catégories qui ont au moins un poste, dans l'ordre de CATEGORIES."""
    presentes = {p["categorie"] for p in postes()}
    return sorted(presentes, key=lambda c: (CATEGORIES.index(c) if c in CATEGORIES else len(CATEGORIES), c))


def candidats(poste_id: int, ids: list | None = None) -> list:
    """Candidats d'un poste ; `ids` restreint la liste aux candidats choisis."""
    with connexion() as c:
        lignes = c.execute("SELECT * FROM candidats WHERE poste_id = ?", (poste_id,))
        return [{"id": r["id"], "nom": r["nom"], **json.loads(r["donnees"])}
                for r in lignes if ids is None or r["id"] in ids]


def _anonymiser_sessions(c, candidats_supprimes: set) -> None:
    """Retire le nom et le profil des candidats supprimés des sessions passées.
    Les notes restent, pour que le résultat de la session soit toujours explicable."""
    for r in c.execute("SELECT id, resultat FROM sessions").fetchall():
        resultat = json.loads(r["resultat"])
        concernes = candidats_supprimes & set(resultat.get("noms", {}))
        for cle in concernes:
            resultat["noms"][cle] = f"Candidat supprimé ({cle})"
            if cle in resultat.get("profils", {}):
                resultat["profils"][cle] = {"competences": {}, "projets": [], "entretien": {}, "certifications": []}
        if concernes:
            c.execute("UPDATE sessions SET resultat = ? WHERE id = ?", (json.dumps(resultat), r["id"]))


def supprimer(table: str, identifiant: int) -> None:
    """Supprime une session, un candidat ou un poste (et ses candidats), y compris des sessions passées."""
    if table not in ("postes", "candidats", "sessions"):
        raise ValueError("Table inconnue")
    with connexion() as c:
        if table != "sessions":
            colonne = "poste_id" if table == "postes" else "id"
            cles = {f"C{r['id']}" for r in c.execute(f"SELECT id FROM candidats WHERE {colonne} = ?", (identifiant,))}
            _anonymiser_sessions(c, cles)
        c.execute(f"DELETE FROM {table} WHERE id = ?", (identifiant,))


def vue_agent(poste_id: int, agent: str, ids: list | None = None) -> tuple:
    """Ce qu'un agent a le droit de lire : son domaine uniquement, sans les noms.

    `ids` restreint la vue aux candidats choisis par le recruteur (tous si absent)."""
    with connexion() as c:
        poste = json.loads(c.execute("SELECT donnees FROM postes WHERE id = ?", (poste_id,)).fetchone()[0])
        lignes = c.execute("SELECT id, donnees FROM candidats WHERE poste_id = ?", (poste_id,)).fetchall()
    vue_poste = {k: poste.get(k, DEFAUTS_POSTE.get(k)) for k in CHAMPS_POSTE[agent]}
    vue_candidats = {}
    for ligne in lignes:
        if ids is not None and ligne["id"] not in ids:
            continue
        donnees = json.loads(ligne["donnees"])
        vue_candidats[f"C{ligne['id']}"] = {k: donnees[k] for k in CHAMPS_CANDIDAT[agent]}
    return vue_poste, vue_candidats


def enregistrer_session(titre: str, resultat: dict) -> int:
    with connexion() as c:
        requete = "INSERT INTO sessions (titre, date, resultat) VALUES (?, ?, ?)"
        date = datetime.now().isoformat(sep=" ", timespec="seconds")
        return c.execute(requete, (titre, date, json.dumps(resultat))).lastrowid


def sessions() -> list:
    with connexion() as c:
        lignes = c.execute("SELECT * FROM sessions ORDER BY id DESC")
        return [{"id": r["id"], "titre": r["titre"], "date": r["date"], **json.loads(r["resultat"])} for r in lignes]


def meta(cle: str) -> str | None:
    with connexion() as c:
        ligne = c.execute("SELECT valeur FROM meta WHERE cle = ?", (cle,)).fetchone()
    return ligne[0] if ligne else None


def definir_meta(cle: str, valeur: str) -> None:
    with connexion() as c:
        c.execute("INSERT OR REPLACE INTO meta (cle, valeur) VALUES (?, ?)", (cle, valeur))


def enregistrer_decision(session_id: int, candidat: str | None, motif: str, recommandation: str | None,
                         methode: str) -> int:
    """Décision finale du recruteur (candidat None = aucun recrutement). Les décisions
    successives sont toutes conservées : c'est la trace de la supervision humaine."""
    with connexion() as c:
        requete = ("INSERT INTO decisions (session_id, candidat, recommandation, methode, motif, date) "
                   "VALUES (?, ?, ?, ?, ?, ?)")
        date = datetime.now().isoformat(sep=" ", timespec="seconds")
        return c.execute(requete, (session_id, candidat, recommandation, methode, motif, date)).lastrowid


def decisions(session_id: int) -> list:
    """Décisions enregistrées pour une session, la plus récente en premier."""
    with connexion() as c:
        lignes = c.execute("SELECT * FROM decisions WHERE session_id = ? ORDER BY id DESC", (session_id,))
        return [dict(r) for r in lignes]
