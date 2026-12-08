# ♟️ Assistant IA d’Analyse Échiquéenne (FFE Chess Agent)

**Projet 13 — Formation AI Engineer OpenClassrooms**

Application web d’analyse échiquéenne : un échiquier Angular permet de jouer des coups ou de charger une position de démonstration. Un backend FastAPI orchestre l’analyse avec LangGraph, à partir de Lichess ou de Stockfish, et peut l’enrichir avec des extraits Wikichess, des vidéos et un conseil en français.

---

## 📋 Table des matières

- [Présentation](#presentation)
- [Fonctionnalités](#fonctionnalites)
- [Architecture](#architecture)
- [Technologies utilisées](#technologies)
- [Orchestration Agentique LangGraph](#langgraph)
- [Système RAG Vectoriel (Milvus & Wikichess)](#rag)
- [Stockage hybride : Milvus et MongoDB](#stockage)
- [Endpoints API FastAPI](#api)
- [Interface Web Interactive (Angular)](#interface)
- [Structure du projet](#structure)
- [Installation et déploiement Docker](#installation)
- [Configuration](#configuration)
- [Scénarios de démonstration](#demonstration)
- [Sécurité et bonnes pratiques](#securite)
- [Limites](#limites)
- [Auteur](#auteur)

---

<a name="presentation"></a>
## 🎯 Présentation

Dans le cadre d’un projet pédagogique pour la Fédération Française des Échecs (FFE), cet assistant aide les joueurs à comprendre une position. L’API reçoit une position au format **FEN** (*Forsyth–Edwards Notation*) et la valide avec `python-chess`. Elle consulte ensuite l’explorateur Lichess : si celui-ci propose des coups, l’agent enrichit l’analyse d’ouverture ; s’il n’en propose aucun, l’agent lance Stockfish.

<a name="fonctionnalites"></a>
## ✅ Fonctionnalités

- Validation des positions FEN et génération d’un échiquier SVG via l’API.
- Consultation des coups joués et des statistiques Blancs / Nuls / Noirs dans la base de parties Lichess, **pas** dans la base Masters.
- Évaluation Stockfish : score en centipions ou indication de mat, avec meilleur coup au format UCI lorsqu’il est disponible.
- Recherche sémantique dans le corpus Wikichess et recherche de tutoriels YouTube intégrables sur la branche théorique.
- Conseil pédagogique en français via Groq, si le service est configuré et répond.
- Tentative d’archivage des analyses complètes dans MongoDB et consultation de l’historique via l’API.
- Échiquier interactif et sept positions de démonstration dans Angular.

<a name="architecture"></a>
## 🏗️ Architecture

### Architecture des services Docker Compose

```mermaid
flowchart LR
    UI["Angular / Nginx — port hôte 4200"] -->|"/api/"| API["FastAPI / LangGraph — port hôte 8000"]
    API --> LIC[Lichess Opening Explorer]
    API --> SF[Stockfish dans le backend]
    API --> MIL[(Milvus)]
    API --> MON[(MongoDB)]
    API --> YT[YouTube Data API v3]
    API --> LLM[Groq]
```

### Workflow décisionnel de l’agent LangGraph

```text
FEN validée → check_lichess
  ├─ Des coups sont retournés → search_rag → fetch_videos ┐
  └─ Aucun coup n’est retourné → run_stockfish           ┤
                                                        ↓
                                               synthesize_coach
                                                        ↓
                             Tentative d’écriture MongoDB → réponse JSON
```

Une erreur Lichess n’équivaut pas à une réponse sans coup : elle interrompt le workflow au lieu de déclencher Stockfish. L’endpoint d’évaluation directe ne dépend pas de Lichess.

<a name="technologies"></a>
## 🛠️ Technologies utilisées

| Couche | Technologies |
|---|---|
| Backend | Python 3.11.10, `uv` 0.5.4 dans le Dockerfile, FastAPI, Uvicorn, Pydantic |
| Orchestration et échecs | LangGraph, `python-chess`, Stockfish |
| Recherche sémantique | Milvus `v2.4.15`, `pymilvus`, `sentence-transformers`, `Qwen/Qwen3-Embedding-0.6B` |
| Historique | MongoDB `7.0`, client asynchrone `motor` |
| Services externes | Lichess Opening Explorer, YouTube Data API v3, Groq (modèle `openai/gpt-oss-120b`) |
| Frontend | Angular, TypeScript, `chess.js`, Nginx `1.27.3-alpine` |
| Déploiement local | Docker Compose, réseau `ffe_network` |

> [!NOTE]
> Les versions de Milvus, MongoDB, Nginx et `uv` sont figées par les images Docker. Les dépendances Python, elles, sont des versions minimales dans `pyproject.toml` : le fichier `uv.lock` fixe les versions exactes installées.

<a name="langgraph"></a>
## 🧠 Orchestration Agentique LangGraph

L’état partagé est défini dans [`state.py`](backend/app/agent/state.py) et le workflow dans [`graph.py`](backend/app/agent/graph.py).

| Étape | Comportement |
|---|---|
| `check_lichess` | Interroge `/lichess` pour les parties standard en blitz, rapide et classique, avec les catégories Elo `2000`, `2200`, `2500`. |
| `decide_next_step` | Choisit la branche théorique si Lichess a renvoyé des coups ; sinon, dirige l’analyse vers Stockfish. |
| `search_rag` | Demande jusqu’à deux extraits à Milvus, à partir du nom de l’ouverture ou, à défaut, de la FEN. |
| `fetch_videos` | Recherche jusqu’à trois vidéos intégrables si le nom de l’ouverture est disponible. |
| `run_stockfish` | Évalue la position à une profondeur de 15 par défaut. Le score est une estimation du moteur, pas une évaluation exacte. |
| `synthesize_coach` | Demande au LLM un conseil en français en une à deux phrases. |

Dans le graphe, un échec ou un dépassement du délai de la recherche RAG ou vidéo donne une liste vide pour cette étape. Les endpoints directs de recherche n’appliquent pas ce même repli.

<a name="rag"></a>
## 🔍 Système RAG Vectoriel (Milvus & Wikichess)

1. **Ingestion** — [`ingest_wikichess.py`](backend/scripts/ingest_wikichess.py) lit le [corpus JSON](backend/data/wikichess_openings.json). Le script découpe les textes par paragraphes. Il segmente les paragraphes longs en blocs de 450 caractères avec un chevauchement de 80 caractères, puis ajoute à chaque bloc le titre, le code ECO et les coups de l’ouverture.
2. **Indexation** — Le modèle `Qwen/Qwen3-Embedding-0.6B` produit des vecteurs normalisés, stockés dans `wikichess_openings` avec la métrique `COSINE`. Le nombre de vecteurs insérés est affiché en fin de script.
3. **Recherche** — [`rag_service.py`](backend/app/services/rag_service.py) charge le modèle à la première recherche et le réutilise dans le même processus. Le premier appel peut être plus lent ; aucun temps de réponse sous la seconde n’est garanti.

> [!WARNING]
> Relancer le script d’ingestion supprime puis recrée la collection `wikichess_openings` si elle existe déjà.

<a name="stockage"></a>
## 🗄️ Stockage hybride : Milvus et MongoDB

| Service | Données | Volume déclaré dans Compose |
|---|---|---|
| Milvus | Vecteurs du corpus Wikichess | `milvus_data` |
| MongoDB | Documents d’analyse dans `ffe_chess.analyses_history`, horodatés en UTC (`created_at`) | `mongo_data` |

Seule la route `/api/v1/analyze/{fen}` tente d’archiver sa réponse. Si l’écriture MongoDB échoue, l’API renvoie quand même l’analyse ; si la lecture échoue, l’historique est vide. Lorsqu’Angular réutilise une analyse en cache, la position n’est pas renvoyée au backend et ne crée pas de nouvelle entrée.

<a name="api"></a>
## 🌐 Endpoints API FastAPI

Documentation interactive : `http://localhost:8000/docs`.

| Méthode | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/healthcheck` | Vérifie que le backend répond ; ne teste pas l’index ni les services externes. |
| `GET` | `/api/v1/moves/{fen}` | Retourne les coups et les statistiques issus de Lichess. |
| `GET` | `/api/v1/evaluate/{fen}` | Lance directement Stockfish (`?depth=15` par défaut). |
| `GET` | `/api/v1/board/{fen}` | Retourne un échiquier SVG (`?size=400` par défaut). |
| `GET` | `/api/v1/vector-search` | Recherche dans Milvus (`?q=...&top_k=3`). |
| `GET` | `/api/v1/videos/{opening}` | Recherche des vidéos YouTube (`?max_results=3` par défaut). |
| `GET` | `/api/v1/analyze/{fen}` | Lance le workflow LangGraph complet et tente d’enregistrer le résultat. |
| `GET` | `/api/v1/history` | Renvoie les analyses enregistrées les plus récentes (`?limit=10`). |

Dans Swagger, colle la FEN complète, espaces compris, dans le champ `fen`.

<a name="interface"></a>
## 🖥️ Interface Web Interactive (Angular)

Nginx sert l’application sur `http://localhost:4200` et transmet les appels `/api/` au backend.

- Clique sur une pièce puis sur une case autorisée pour jouer un coup. La FEN est mise à jour et l’analyse est demandée automatiquement. L’échiquier peut être réinitialisé ou retourné.
- Le menu propose sept positions : départ, Sicilienne, Espagnole, Gambit Dame Refusé, Mat du Berger, coup hors théorie et finale Roi + Pion.
- Le panneau d’analyse affiche, selon la réponse, la branche choisie, les statistiques Lichess ou le résultat Stockfish, le conseil du coach et les extraits ou vidéos disponibles.
- Le libellé « Masters / 2000+ » présent dans l’interface ne correspond pas à la source réelle : les statistiques viennent de la base Lichess.

<a name="structure"></a>
## 📁 Structure du projet

```text
Projet13/
├── backend/
│   ├── app/
│   │   ├── agent/                 # Graphe LangGraph et état partagé
│   │   ├── api/v1/endpoints.py    # Routes d’analyse et de consultation
│   │   ├── schemas/chess.py       # Modèles Pydantic
│   │   ├── services/             # Clients et logique d’analyse
│   │   └── main.py               # Application FastAPI et route de santé
│   ├── data/wikichess_openings.json
│   ├── scripts/ingest_wikichess.py
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
│   ├── src/app/                   # Échiquier, scénarios, modèles et client API
│   ├── Dockerfile                 # Image Nginx ; copie le build Angular local
│   ├── nginx.conf
│   ├── proxy.conf.json            # Proxy du serveur de développement Angular
│   ├── package.json
│   └── package-lock.json
├── docker-compose.yml
├── .env.example
└── README.md
```

### Fichiers principaux

| Fichier | Rôle |
|---|---|
| [`docker-compose.yml`](docker-compose.yml) | Définit les quatre services, les ports, les volumes et les contrôles de santé. |
| [`backend/app/agent/graph.py`](backend/app/agent/graph.py) | Définit le routage entre Lichess et Stockfish et les étapes d’enrichissement. |
| [`backend/scripts/ingest_wikichess.py`](backend/scripts/ingest_wikichess.py) | Vectorise le corpus et l’insère dans Milvus. |
| [`frontend/src/app/app.ts`](frontend/src/app/app.ts) | Gère l’échiquier et contient les FEN des démonstrations. |

<a name="installation"></a>
## 📦 Installation et déploiement Docker

### Prérequis

- Git, Docker et Docker Compose v2.
- Node.js et npm pour compiler Angular avant la construction de l’image Nginx. Utiliser une version compatible avec le verrou npm, par exemple **Node.js 24.x à partir de 24.15.0**.
- Un accès Internet pour installer les dépendances, télécharger le modèle et contacter les API. Les clés externes sont détaillées dans [Configuration](#configuration).

### 1. Cloner le dépôt et préparer `.env`

```bash
git clone https://github.com/lealjo27/Projet13.git
cd Projet13
cp .env.example .env
```

Remplace les valeurs d’exemple des services que tu veux utiliser. Laisse les autres clés vides. Compose a besoin du fichier `.env` même si tu n’utilises ni YouTube ni Groq.

### 2. Compiler Angular, puis démarrer la stack

```bash
cd frontend
npm ci
npm run build
cd ..
docker compose up --build -d
docker compose ps
```

Le [Dockerfile frontend](frontend/Dockerfile) ne compile pas Angular : il copie `frontend/dist/frontend/browser/` dans Nginx. Après un changement dans le frontend, relance `npm run build` depuis `frontend/`, puis `docker compose up --build -d frontend` depuis la racine.

Milvus, MongoDB et le backend ont un contrôle de santé. Le frontend doit être démarré, mais n’affiche pas `healthy` car aucun contrôle ne lui est défini. Si le backend ne démarre pas, consulte `docker compose logs backend` ; si la construction de son image échoue, isole l’étape avec `docker compose build backend`.

En développement, Compose monte `backend/app`, `backend/scripts` et `backend/data` dans le conteneur et lance Uvicorn avec `--reload` : une modification du backend est prise en compte sans reconstruire l’image. En revanche, toute modification des dépendances (`pyproject.toml`) ou du Dockerfile exige `docker compose up --build -d backend`.

### 3. Indexer le corpus Wikichess dans Milvus

Une fois le backend démarré :

```bash
docker compose exec backend python /app/scripts/ingest_wikichess.py
```

Le script peut télécharger le modèle au premier lancement. Compose ne déclare pas de volume persistant pour le cache Hugging Face. L’index Milvus, lui, est conservé dans `milvus_data` : il n’est pas nécessaire de relancer l’ingestion après un simple redémarrage avec le même volume.

### 4. Accéder aux interfaces

- **Application Angular** : `http://localhost:4200`
- **Swagger UI** : `http://localhost:8000/docs`

<a name="configuration"></a>
## ⚙️ Configuration

Le fichier `.env` se trouve à la racine, à côté de `docker-compose.yml`.

| Variable | Rôle avec Docker Compose |
|---|---|
| `GROQ_API_KEY` | Active la génération du conseil par Groq. Sans clé, le backend affiche un message de désactivation. |
| `YOUTUBE_API_KEY` | Permet de rechercher des vidéos via YouTube Data API v3. Sans clé, le graphe continue sans vidéo. |
| `LICHESS_API_TOKEN` | Facultatif dans le code : le jeton est envoyé seulement s’il est renseigné. Il est présent (vide) dans `.env.example`. |
| `MONGO_PORT` | Port publié sur l’hôte pour MongoDB (`27017` par défaut, valeur présente dans `.env.example`). Le port interne reste `27017`. |
| `MILVUS_HOST`, `MILVUS_PORT` | Compose impose `milvus` et `19530` dans le conteneur backend. |
| `MONGO_URI`, `MONGO_DB_NAME` | Compose impose `mongodb://mongodb:27017` et `ffe_chess` dans le conteneur backend. |

Les ports hôte de l’API (`8000`) et du frontend (`4200`) sont définis dans `docker-compose.yml`. `BACKEND_PORT` et `FRONTEND_PORT` ne les modifient pas.

<a name="demonstration"></a>
## ▶️ Scénarios de démonstration

### 1. Branche théorique : Lichess, RAG, YouTube et coach

Dans le menu Angular, sélectionne l’une de ces positions :

| Position | FEN du menu |
|---|---|
| Défense Sicilienne (`1. e4 c5`) | `rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2` |
| Partie Espagnole / Ruy Lopez | `r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3` |

Si Lichess renvoie des coups, vérifie les statistiques et le badge de la branche théorique. Les extraits dépendent de l’index Milvus ; les vidéos et le conseil dépendent aussi de leur configuration et de la disponibilité des API.

### 2. Branche hors théorie et évaluation Stockfish

- Pour observer le routage, sélectionne **Coup hors théorie (Stockfish)**. Le moteur est appelé si Lichess répond sans aucun coup.
- Pour vérifier Stockfish indépendamment de Lichess, ouvre `GET /api/v1/evaluate/{fen}` dans Swagger et colle la FEN du **Mat du Berger** : `r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4`. Le résultat attendu est un mat en un avec `h5f7` (`Qxf7#`). Le même scénario dans Angular ne force pas la branche Stockfish.
- Pour évaluer la position du menu **Finale Roi + Pion (Opposition)**, utilise la même route avec `8/8/4k3/8/4P3/4K3/8/8 w - - 0 1`.

### 3. Vérifier la persistance dans MongoDB

Lance une nouvelle analyse via `GET /api/v1/analyze/{fen}`, puis consulte `GET /api/v1/history?limit=5`. Vérifie que l’entrée apparaît, recrée les conteneurs avec les commandes ci-dessous et consulte à nouveau l’historique. N’ajoute pas `-v` à `down` : cette option supprime les volumes déclarés.

```bash
docker compose down
docker compose up -d
```

<a name="securite"></a>
## 🔐 Sécurité et bonnes pratiques

- Garde les clés dans `.env`, ignoré par Git. Ne versionne que `.env.example`, sans secrets réels.
- Le backend construit les URL d’intégration YouTube. Angular les déclare fiables via `bypassSecurityTrustResourceUrl()` ; cet appel ne valide pas l’URL.
- MongoDB et Milvus communiquent sur le réseau Docker, mais leurs ports sont aussi publiés sur l’hôte. L’API ne comporte pas d’authentification utilisateur. N’expose pas cette configuration de démonstration telle quelle sur Internet.

<a name="limites"></a>
## ⚠️ Limites

- Le corpus Wikichess couvre une sélection d’ouvertures ; il ne constitue pas un répertoire exhaustif des codes ECO ni des finales.
- L’agent analyse une position à la fois : pas d’analyse complète d’un fichier PGN ni de mémoire conversationnelle.
- La branche automatique dépend de Lichess. Pour une évaluation sans cette dépendance, utilise l’endpoint Stockfish direct.
- L’historique est commun : il n’est pas isolé par joueur et la persistance n’est pas garantie en cas de panne MongoDB.

---

<a name="auteur"></a>
## 👤 Auteur

**Jo — [@lealjo27](https://github.com/lealjo27)**  
Projet réalisé dans le cadre de la formation **AI Engineer OpenClassrooms**.