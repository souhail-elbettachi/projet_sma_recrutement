"""Lance une session multi-agents :  python lancer_session.py <id_du_poste> [id_candidat ...]

Sans identifiant de candidat, tous les candidats du poste sont comparés.

Sortie standard : une ligne « PROGRES {json} » par étape du protocole (suivi en direct),
puis, en dernière ligne, le numéro de la session enregistrée.

La session tourne dans son propre processus, avec le serveur XMPP intégré à SPADE.
"""

import json
import sys

import spade

from recrutement import base
from recrutement.evaluation import AGENTS
from recrutement.agents import executer
from recrutement.validation import valider_candidat, valider_poste


def main(poste_id: int, ids: list | None = None) -> int:
    poste = base.poste(poste_id)
    candidats = base.candidats(poste_id, ids)
    if ids is not None and len(candidats) != len(set(ids)):
        print("Un des candidats choisis n'appartient pas à ce poste.", file=sys.stderr)
        return 1
    if poste is None or len(candidats) < 2:
        print("Il faut un poste existant et au moins deux candidats.", file=sys.stderr)
        return 1
    erreurs = [f"poste : {e}" for e in valider_poste(poste)]
    erreurs += [f"{c['nom']} : {e}" for c in candidats for e in valider_candidat(c)]
    if erreurs:
        print("Données invalides, session annulée :\n- " + "\n- ".join(erreurs), file=sys.stderr)
        return 1

    sortie = {}

    def signaler(etape: dict) -> None:
        print("PROGRES " + json.dumps(etape), flush=True)

    async def principal():
        try:
            sortie["resultat"] = await executer(poste_id, ids, poste.get("veto"), suivi=signaler)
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
    resultat["veto"] = poste.get("veto", list(AGENTS))
    # Instantané des profils, pour les graphiques et l'audit même si la base change ensuite
    resultat["poste"] = {k: v for k, v in poste.items() if k not in ("id", "titre")}
    resultat["profils"] = {f"C{c['id']}": {k: v for k, v in c.items() if k not in ("id", "nom")} for c in candidats}
    print(base.enregistrer_session(poste["titre"], resultat))
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), [int(x) for x in sys.argv[2:]] or None))
