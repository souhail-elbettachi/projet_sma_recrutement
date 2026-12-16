# Systèmes multi-agents pour une décision collective

Cas d'étude : l'aide à la décision dans le recrutement. Cinq agents SPADE évaluent,
argumentent, négocient et votent. Le recruteur garde la décision finale.

## Installation (testé avec Python 3.13 sous Linux)

    python -m venv .venv
    source .venv/bin/activate        # Windows : .venv\Scripts\activate
    pip install -r requirements.txt

## Utilisation

    streamlit run app.py

Au premier lancement, des données fictives sont chargées automatiquement (le scénario
pédagogique et sept postes avec huit candidats aléatoires chacun, graine 2026).

1. Page « Postes » : filtrer par catégorie, ajouter un poste, ou charger d'autres données
   (« Données de démonstration » : scénario pédagogique, ou postes et candidats aléatoires
   avec le nombre de candidats et une graine au choix).
2. Page « Candidats » : filtrer par catégorie puis par poste, ajouter un candidat ou des
   candidats aléatoires.
3. Page « Évaluation » : choisir la catégorie et le poste, comparer tous les candidats ou
   en sélectionner certains (au moins deux), puis « Démarrer les agents ».
4. Page « Résultats » : classement, désaccords, négociation, explication.

Les catégories sont Informatique, Finance, Marketing, Ressources humaines, Ingénierie et
Autre. Elles servent à filtrer l'affichage : les agents ne les voient pas et elles
n'influencent aucune note. En ligne de commande :
`python lancer_session.py <poste> [<candidat> ...]` (sans candidat : tous).

Aucun serveur à installer : le serveur XMPP intégré à SPADE démarre avec chaque session
(port 5222 ; une seule session à la fois).

## Les agents

| Agent | Données lues | Sensibilité aux arguments | Concession par tour |
|---|---|---|---|
| Technique | compétences | 0,6 | 6 |
| Expérience | années, projets | 0,7 | 8 |
| Formation | études, certifications | 0,8 | 11 |
| Compétences Comportementales | grille d'entretien | 0,6 | 8 |
| Coordinateur | messages uniquement | ne vote pas | sans objet |

## Protocole

1. Évaluation indépendante, puis échange des notes.
2. Jusqu'à 3 tours : proposition, argumentation (réserves), acceptation ou refus.
3. Arrêt dès qu'un candidat est accepté par les quatre évaluateurs.
4. Publication des réserves restantes, puis vote.

Une réserve entendue retire à l'opinion : sensibilité × pénalité
(mineure 5, majeure 10, bloquante 20). Un agent accepte un candidat si son opinion est
à moins de « concession × (tour − 1) » points de son préféré, et qu'il n'a pas
lui-même de réserve bloquante.

## Décision

Ordre du classement : admissibilité, consensus, score de la méthode choisie
(vote pondéré, Borda ou Copeland), puis score pondéré en cas d'égalité.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `recrutement/agents.py` | agents SPADE et protocole |
| `recrutement/evaluation.py` | critères de chaque domaine |
| `recrutement/negociation.py` | opinions, arguments, concessions |
| `recrutement/vote.py` | algorithmes de décision |
| `recrutement/base.py` | SQLite et cloisonnement des données |
| `recrutement/presentation.py` | messages en français |
| `app.py` | interface Streamlit |
| `recrutement/demonstration.py` | scénario pédagogique et données aléatoires |
| `lancer_session.py` | lancement d'une session |

## Tests

    python -m pytest

## Limites

- Les agents s'exécutent sur une seule machine et dans un même processus : ils sont
  autonomes (états privés, communication par messages), mais non répartis.
- Le cloisonnement des données est assuré par le code, pas par des droits d'accès.
- Les pénalités, concessions et pondérations sont des choix de conception à justifier.
- Le scénario pédagogique a été construit pour provoquer un désaccord ; les données
  aléatoires ne le sont pas et servent seulement à tester.
- Les notes d'entretien sont saisies par une personne et héritent de ses biais.
- Données fictives uniquement ; un usage réel relèverait notamment de la loi 09-08.
