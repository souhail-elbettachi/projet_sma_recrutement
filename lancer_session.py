"""Lance une session multi-agents :  python lancer_session.py <id_du_poste> [id_candidat ...]

Sans identifiant de candidat, tous les candidats du poste sont comparés.

La session tourne dans son propre processus, avec le serveur XMPP intégré à SPADE.
"""

import sys

import spade

from recrutement import base
from recrutement.agents import executer


def main(poste_id: int, ids: list | None = None) -> int:
    poste = next((p for p in base.postes() if p["id"] == poste_id), None)
    candidats = base.candidats(poste_id, ids)
    if ids is not None and len(candidats) != len(set(ids)):
        print("Un des candidats choisis n'appartient pas à ce poste.", file=sys.stderr)
        return 1
    if poste is None or len(candidats) < 2:
        print("Il faut un poste existant et au moins deux candidats.", file=sys.stderr)
        return 1

    sortie = {}

    async def principal():
        try:
            sortie["resultat"] = await executer(poste_id, ids)
        except Exception as erreur:
            sortie["erreur"] = str(erreur) or type(erreur).__name__

    spade.run(principal(), embedded_xmpp_server=True)

    if "resultat" not in sortie:
        print(f"Échec de la session : {sortie.get('erreur', 'serveur XMPP indisponible (port 5222 occupé ?)')}",
              file=sys.stderr)
        return 1
    resultat = sortie["resultat"]
    resultat["noms"] = {f"C{c['id']}": c["nom"] for c in candidats}
    resultat["poids"] = poste["poids"]
    resultat["categorie"] = poste["categorie"]
    print(base.enregistrer_session(poste["titre"], resultat))
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), [int(x) for x in sys.argv[2:]] or None))
