# Systèmes multi-agents pour une décision collective

[![tests](https://github.com/souhail-elbettachi/projet_sma_recrutement/actions/workflows/tests.yml/badge.svg)](https://github.com/souhail-elbettachi/projet_sma_recrutement/actions/workflows/tests.yml)

Cas d'étude : l'aide à la décision dans le recrutement. Cinq agents SPADE évaluent,
argumentent, négocient et votent. Le recruteur garde la décision finale.

![Recommandation des agents sur des candidats fictifs](docs/images/resultats.png)

<details>
<summary>Liste des postes</summary>

![Postes](docs/images/postes.png)

</details>

## Installation (testé avec Python 3.13 sous Linux)

    python -m venv .venv
    source .venv/bin/activate        # Windows : .venv\Scripts\activate
    pip install -r requirements.txt

## Utilisation

    streamlit run app.py

Au premier lancement, des données fictives sont chargées automatiquement (le scénario
pédagogique et sept postes avec huit candidats aléatoires chacun, graine 2034, choisie pour que chaque poste garde au moins trois candidats admissibles).

Le menu latéral suit le parcours : **1 · Préparer** (Postes, Candidats) puis **2 · Décider**
(Évaluation, Résultats).

1. Page « Postes » : tableau compact filtrable (catégorie, recherche) ; cliquer une ligne affiche
   la fiche du poste (modifier, voir ses candidats, supprimer). « Nouveau poste » ouvre un
   formulaire. Les données de démonstration se chargent en bas de page.
2. Page « Candidats » : même principe, par poste ; la colonne « Infos manquantes » signale
   les profils incomplets. « Depuis un CV (PDF) » préremplit le formulaire (voir plus bas).
   « Fichier CSV / Excel » charge des candidats depuis un fichier CSV ou Excel
   (modèles téléchargeables ; chaque ligne est validée et les lignes en erreur sont signalées).
3. Page « Évaluation » : choisir le poste, comparer tous les candidats ou une sélection
   (au moins deux), puis « Démarrer les agents ». Les étapes de la négociation s'affichent
   en direct (propositions, réserves, acceptations, consensus, vote).
4. Page « Résultats » : un encadré résume la recommandation et ses raisons, puis les onglets
   Classement (exports CSV/JSON), Pourquoi ce résultat ?, Profil et poste (radar du candidat
   face aux exigences du poste, avec comparaison possible), Négociation (un tableau par tour),
   Avis des agents, Et si ? et Décision.

Dans les formulaires, intitulés, compétences, thèmes de projets, domaines et certifications
se choisissent dans des listes de suggestions (`recrutement/catalogue.py`, complétées par
les valeurs déjà enregistrées) ; on peut toujours taper une autre valeur.
Toute suppression demande une confirmation, et les profils sont validés à l'enregistrement
et avant chaque session.

Les catégories sont Informatique, Finance, Marketing, Ressources humaines, Ingénierie et
Autre. Elles servent à filtrer l'affichage : les agents ne les voient pas et elles
n'influencent aucune note. En ligne de commande :
`python lancer_session.py <poste> [<candidat> ...]` (sans candidat : tous).

Aucun serveur à installer : le serveur XMPP intégré à SPADE démarre avec chaque session
(port 5222 ; une seule session à la fois, les autres attendent).

## Lecture des CV

![Lecture d'un CV fictif](docs/images/lecture_cv.png)

Le PDF est lu, le formulaire est prérempli, et le recruteur vérifie avant d'enregistrer. Un
exemple est fourni : `docs/exemples/cv_fictif.pdf`.

- Chaque valeur est affichée avec l'extrait du CV qui la justifie ; l'absent reste « non renseigné ».
- Le niveau d'une compétence n'est repris que s'il est écrit (« Python 4/5 », « SQL (avancé) »).
- L'entretien n'est jamais déduit d'un CV. La lecture ne note pas et ne choisit pas.
- Le fichier PDF n'est pas conservé.

Par défaut, la lecture se fait **par règles**, sans rien envoyer à l'extérieur. Une **IA** peut la
remplacer : toute API compatible OpenAI, par exemple Ollama en local. Variables d'environnement
(ou « Secrets » de l'hébergeur, jamais dans le dépôt) :

    IA_URL = "http://localhost:11434/v1"
    IA_MODELE = "nom-du-modele"
    IA_CLE = ""

Une valeur proposée par l'IA dont l'extrait ne figure pas dans le CV est rejetée. Avec une API
distante, le texte du CV quitte la machine : l'interface le signale et l'IA est désactivée par défaut.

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
   Au tour 1, chaque agent propose son préféré ; ensuite, parmi les candidats qu'il juge
   acceptables, celui qui satisfait le mieux l'agent le moins satisfait (d'après les notes
   et opinions annoncées). Un candidat que personne ne préférait peut ainsi émerger.
3. Arrêt dès qu'un candidat est accepté par les quatre évaluateurs.
4. Publication des réserves restantes, puis vote.

Une réserve entendue retire à l'opinion : sensibilité × pénalité
(mineure 5, majeure 10, bloquante 20). Un agent accepte un candidat si son opinion est
à moins de « concession × (tour − 1) » points de son préféré, et qu'il n'a pas
lui-même de réserve bloquante (s'il dispose du droit de veto, réglable par poste).

**Opinion et vote sont distincts.** L'opinion, révisée par les arguments, guide la
négociation. Le vote est la note du domaine de l'agent, jamais révisée : une réserve est
déjà comptée par l'agent qui l'émet, et la recompter chez les trois autres ferait peser
quatre fois le même défaut. Des votes indépendants sont aussi l'hypothèse du théorème du
jury de Condorcet. La négociation agit donc sur la décision par le consensus et les vetos.

## Évaluation

- **Donnée manquante** : une valeur « non renseignée » est retirée du calcul au lieu de
  compter comme la pire note. Une compétence obligatoire inconnue compte pour moitié et donne
  une réserve majeure « à vérifier » : cacher une faiblesse ne doit pas rapporter. Sans aucune donnée dans un domaine, la note est neutre (50).
- **Correspondance souple** des thèmes, domaines et certifications (accents, casse, pluriels,
  « Informatique » reconnu dans « Génie informatique »).
- **Certifications utiles** : si le poste en donne la liste, seules celles-ci comptent.
- **Droit de veto** : le poste indique quels agents peuvent écarter un candidat par une
  réserve bloquante (tous par défaut). Sans veto, la réserve pèse dans la négociation
  mais n'écarte pas.

## Décision

Ordre du classement : admissibilité, consensus, score de la méthode choisie
(vote pondéré, Borda ou Copeland), puis score pondéré en cas d'égalité.

Le recruteur enregistre sa décision finale dans l'onglet « Décision » ; un motif est
obligatoire s'il s'écarte de la recommandation. Toutes les décisions sont conservées
(table `decisions`), ce qui trace la supervision humaine.

## La négociation change-t-elle la décision ?

    python experience.py --csv docs/resultats_experience.csv

2 000 sessions simulées par ligne (graine 2026), mêmes candidats écartés dans les deux cas :

| Candidats | Accord unanime | Gagnant différent du vote pondéré | Score pondéré perdu | Note la plus basse gagnée |
|---|---|---|---|---|
| 4 | 66,4 % | 8,5 % | 3,1 | 6,5 |
| 8 | 54,1 % | 9,3 % | 2,8 | 6,5 |
| 15 | 39,8 % | 8,5 % | 2,4 | 9,1 |

La négociation change rarement le gagnant. Quand elle le fait, elle cède environ 3 points de score
pondéré pour un candidat plus équilibré : la note de l'agent le moins satisfait monte de 6 à 9 points.
Le résultat dépend des réglages : avec 8 candidats, le gagnant change dans 2,5 % des sessions si les
concessions sont divisées par deux, et dans 20,5 % si elles sont multipliées par 1,5.
Ces candidats sont fictifs : les chiffres décrivent le système, pas de vrais recrutements.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `recrutement/agents.py` | agents SPADE et protocole |
| `recrutement/evaluation.py` | critères de chaque domaine |
| `recrutement/negociation.py` | opinions, arguments, concessions |
| `recrutement/vote.py` | algorithmes de décision |
| `recrutement/base.py` | SQLite, cloisonnement des données, décisions |
| `recrutement/validation.py` | contrôle des profils de postes et de candidats |
| `recrutement/catalogue.py` | suggestions proposées dans les formulaires |
| `recrutement/importation.py` | import de candidats (CSV, Excel) |
| `recrutement/lecture_cv.py` | lecture des CV en PDF (règles ou IA) |
| `recrutement/presentation.py` | messages en français |
| `app.py` | interface Streamlit |
| `recrutement/demonstration.py` | scénario pédagogique et données aléatoires |
| `lancer_session.py` | lancement d'une session |
| `experience.py` | négociation comparée au vote simple |

## Tests

    python -m pytest

## Limites

- Les agents s'exécutent sur une seule machine et dans un même processus : ils sont
  autonomes (états privés, communication par messages), mais non répartis.
- Le cloisonnement des données est assuré par le code, pas par des droits d'accès.
- Les pénalités, concessions et pondérations sont des choix de conception à justifier.
- Les agents suivent des règles fixes : une même session donne toujours le même résultat.
- Une seule session à la fois (port 5222 fixe) : les suivantes attendent leur tour ; l'expéditeur d'un message n'est pas
  authentifié (le champ « auteur » fait foi).
- La lecture des CV ne traite pas les CV scannés (images) et se trompe sur les mises en page
  inhabituelles : la vérification humaine est nécessaire.
- La base est partagée par tous les visiteurs de l'application, sans compte utilisateur.
- La surqualification n'est pas prise en compte.
- Le scénario pédagogique a été construit pour provoquer un désaccord ; les données
  aléatoires ne le sont pas et servent seulement à tester.
- Les notes d'entretien sont saisies par une personne et héritent de ses biais.
- Données fictives uniquement ; un usage réel relèverait notamment de la loi 09-08.

## Auteurs

Souhail El Bettachi et Youssef Benayad, Master Big Data & Intelligence Artificielle,
Université Ibn Tofail. Encadrement : Mme Najat Rafalia.
