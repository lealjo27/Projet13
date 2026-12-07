# ♟️ Assistant IA d’Analyse Échiquéenne (FFE Chess Agent)

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" alt="Python" width="50" height="50"/>
  &nbsp;
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/fastapi/fastapi-original.svg" alt="FastAPI" width="50" height="50"/>
  &nbsp;
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/angular/angular-original.svg" alt="Angular" width="50" height="50"/>
  &nbsp;
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/mongodb/mongodb-original.svg" alt="MongoDB" width="50" height="50"/>
  &nbsp;
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/docker/docker-original.svg" alt="Docker" width="50" height="50"/>
</p>


<p align="center">
  <strong>Projet 13 — Formation AI Engineer OpenClassrooms </strong>
</p>

<p align="center">
  Application Full-Stack d’analyse échiquéenne orchestrée par un agent <strong>LangGraph</strong> combinant explorateur d’ouvertures <strong>Lichess</strong>, moteur tactique <strong>Stockfish</strong>, recherche sémantique RAG <strong>Milvus</strong>, tutoriels <strong>YouTube</strong>, persistance <strong>MongoDB</strong> et interface interactive <strong>Angular</strong>.
</p>

---

## 📋 Table des matières

- [🎯 Présentation](#-présentation)
- [✅ Fonctionnalités](#-fonctionnalités)
- [🏗️ Architecture](#️-architecture)
- [🛠️ Technologies utilisées](#️-technologies-utilisées)
- [🧠 Orchestration Agentique LangGraph](#-orchestration-agentique-langgraph)
- [🔍 Système RAG Vectoriel (Milvus & Wikichess)](#-système-rag-vectoriel-milvus--wikichess)
- [🗄️ Stockage hybride : Milvus et MongoDB](#️-stockage-hybride--milvus-et-mongodb)
- [🌐 Endpoints API FastAPI](#-endpoints-api-fastapi)
- [🖥️ Interface Web Interactive (Angular)](#️-interface-web-interactive-angular)
- [📁 Structure du projet](#-structure-du-projet)
- [📦 Installation et déploiement Docker](#-installation-et-déploiement-docker)
- [⚙️ Configuration](#️-configuration)
- [▶️ Scénarios de démonstration](#️-scénarios-de-démonstration)
- [🔐 Sécurité et bonnes pratiques](#-sécurité-et-bonnes-pratiques)
- [⚠️ Limites](#️-limites)
- [🔭 Perspectives](#-perspectives)
- [👤 Auteur](#-auteur)

---

## 🎯 Présentation

La **Fédération Française des Échecs (FFE)** souhaite doter ses joueurs et entraîneurs d’un assistant pédagogique intelligent capable d’analyser n’importe quelle position d’échecs au format **FEN** (*Forsyth-Edwards Notation*) et d’adapter dynamiquement sa stratégie d’analyse.

Le **Projet 13** met en œuvre une architecture microservices containerisée et pilotée par un agent **LangGraph** permettant de :

- valider syntaxiquement et légalement toute position **FEN** et en générer un rendu graphique **SVG** ;
- interroger la base des maîtres **Lichess Opening Explorer** pour identifier le code ECO, le nom de l’ouverture et les statistiques humaines ;
- router intelligemment l’analyse selon le contexte :
  - **branche théorique :** enrichissement par recherche vectorielle **RAG (Milvus)** sur un corpus stratégique **Wikichess**, récupération de tutoriels vidéo intégrables (**YouTube Data API v3**) ;
  - **branche hors théorie :** bascule automatique vers le moteur d’échecs **Stockfish** pour calculer l’évaluation exacte (centipions ou mat) et le meilleur coup ;
- synthétiser l’ensemble des données en un conseil pédagogique clair en français via un **LLM** ;
- archiver l’historique des analyses dans **MongoDB** et exposer l’expérience via une interface **Angular** dotée d’un échiquier interactif.

> [!NOTE]
> L’ensemble de l’architecture repose sur **Docker Compose** avec des versions d’images figées, des contrôles de santé (*healthchecks*) et des volumes persistants garantissant la conservation des index vectoriels et de l’historique entre les redémarrages.

---

## ✅ Fonctionnalités

- ✅ Validation stricte des chaînes **FEN** avec `python-chess` et génération dynamique d’échiquiers **SVG**
- ✅ Orchestration conditionnelle multi-outils avec **LangGraph** (`check_lichess` → `search_rag` / `fetch_videos` ou `run_stockfish` → `synthesize_coach`)
- ✅ Statistiques d’ouvertures en temps réel via l’API asynchrone **Lichess Opening Explorer** (taux de victoires Blancs / Nuls / Noirs)
- ✅ Évaluation tactique haute précision via le binaire système **Stockfish** (`depth=15`, score en centipawns ou mat en $N$ coups)
- ✅ Recherche sémantique **RAG** avec **Milvus** (`COSINE`) et le modèle d’embedding `Qwen/Qwen3-Embedding-0.6B` sur le corpus **Wikichess**
- ✅ Recommandation automatique de tutoriels **YouTube** filtrés et intégrables en streaming (`embed_url`)
- ✅ Génération d’un conseil d’entraîneur personnalisé en français via **LLM**
- ✅ Persistance des analyses dans **MongoDB** (`ffe_chess.analyses_history`) avec consultation via `GET /api/v1/history`
- ✅ Interface **Angular** responsive avec échiquier interactif, sélecteur de **7 positions de démonstration** et proxy reverse **Nginx**

---

## 🏗️ Architecture

### Architecture microservices (Docker Compose)

```mermaid
flowchart LR
    UI[Frontend Angular / Nginx :4200]
    API[Backend FastAPI / LangGraph :8000]
    LIC[Lichess Opening API]
    SF[Moteur Stockfish Local]
    MIL[(Milvus Vector DB :19530)]
    MON[(MongoDB :27017)]
    YT[YouTube Data API v3]
    LLM[LLM Coach API]

    UI -->|"/api/v1/*"| API
    API --> LIC
    API --> SF
    API --> MIL
    API --> YT
    API --> LLM
    API --> MON
```

### Workflow décisionnel de l’agent LangGraph

```text
Position FEN validée (python-chess)
                ↓
   [Nœud 1 : check_lichess]
   Interrogation base Lichess
                ↓
     < Position théorique ? >
       ├── OUI ──▶ [search_rag (Milvus)] ──▶ [fetch_videos (YouTube)] ──┐
       └── NON ──▶ [run_stockfish (Calcul tactique)] ───────────────────┼──▶ [synthesize_coach (LLM)]
                                                                        ↓
                                                      Sauvegarde MongoDB & Réponse JSON
```

---

## 🛠️ Technologies utilisées

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original-wordmark.svg" alt="Python" width="70"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/fastapi/fastapi-original-wordmark.svg" alt="FastAPI" width="70"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/angular/angular-original.svg" alt="Angular" width="55"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/mongodb/mongodb-original-wordmark.svg" alt="MongoDB" width="70"/>
</p>

| Besoin | Technologie |
|---|---|
| Langage Backend & Gestionnaire | Python `3.11.10-slim`, `uv` (`0.5.4`) |
| Framework API & Validation | FastAPI, Uvicorn, Pydantic v2 |
| Orchestration Agentique | LangGraph (`StateGraph`) |
| Logique Échiquéenne & Moteur | `python-chess`, `stockfish` (`/usr/games/stockfish`) |
| Base Vectorielle & Embeddings | Milvus `v2.4.15` (`pymilvus`), `sentence-transformers` (`Qwen/Qwen3-Embedding-0.6B`) |
| Base Documentaire & Historique | MongoDB `7.0` (`motor` asynchrone) |
| APIs Externes & LLM | `httpx` (Lichess & LLM), `google-api-python-client` (YouTube Data API v3) |
| Frontend & Serveur Web | Angular, TypeScript, Nginx `1.27.3-alpine` |
| Conteneurisation | Docker & Docker Compose (`ffe_network`) |

---

## 🧠 Orchestration Agentique LangGraph

Le cerveau de l’application est modélisé dans `backend/app/agent/` sous la forme d’une machine à états (`ChessAgentState` dans `state.py` et `StateGraph` dans `graph.py`) :

| Nœud / Arête | Rôle dans le graphe |
|---|---|
| `check_lichess` | Point d’entrée : interroge Lichess Opening Explorer (`blitz,rapid,classical`, Elo `2000–2500`) et détermine `is_theoretical`. |
| `decide_next_step` | **Arête conditionnelle :** route vers `search_rag` si la position est théorique, sinon bascule sur `run_stockfish`. |
| `search_rag` | Interroge Milvus à partir du nom de l’ouverture détectée pour extraire les plans stratégiques Wikichess. |
| `fetch_videos` | Recherche jusqu’à 3 tutoriels vidéo YouTube intégrables (`videoEmbeddable="true"`) correspondant à l’ouverture. |
| `run_stockfish` | Évalue la position hors théorie à profondeur `15` et extrait le meilleur coup (`best_move`) ainsi que le score (`cp` ou `mate`). |
| `synthesize_coach` | **Nœud final :** appelle le service LLM pour rédiger une synthèse pédagogique de 3 à 4 phrases en français. |

---

## 🔍 Système RAG Vectoriel (Milvus & Wikichess)

Le pipeline de Retrieval-Augmented Generation repose sur deux composants complémentaires :

1. **Ingestion hors ligne (`backend/scripts/ingest_wikichess.py`) :**
   - Lecture du corpus structuré `backend/data/wikichess_openings.json` couvrant les grandes ouvertures classiques (Italienne, Espagnole, Défense Sicilienne, Défense Française, Gambit Dame).
   - Découpage sémantique par paragraphes (**chunking** de 450 caractères avec chevauchement de 80 caractères) enrichi du titre, du code ECO et des coups théoriques.
   - Encodage vectoriel normalisé avec **`Qwen/Qwen3-Embedding-0.6B`** et indexation dans la collection Milvus `wikichess_openings` (métrique `COSINE`).
2. **Recherche temps réel (`backend/app/services/rag_service.py`) :**
   - Chargement unique en mémoire RAM du modèle d’embedding (*Singleton*) afin de garantir des temps de réponse inférieurs à la seconde.
   - Comparaison par similarité cosinus et restitution des passages les plus pertinents accompagnés de leur score.

---

## 🗄️ Stockage hybride : Milvus et MongoDB

L’application combine deux moteurs de persistance complémentaires isolés sur le réseau Docker `ffe_network` :

- **Milvus Standalone (`ffe_milvus_standalone`, volume `ffe_milvus_data`) :** base vectorielle dédiée à l’indexation et la recherche sémantique haute performance des fiches théoriques Wikichess (`12` vecteurs indexés).
- **MongoDB (`ffe_mongodb`, volume `ffe_mongo_data`) :** base NoSQL documentaire gérée de manière asynchrone via `MongoService` (`motor`). Chaque analyse complétée par LangGraph est archivée dans `ffe_chess.analyses_history` avec horodatage UTC (`created_at`), assurant traçabilité et repli silencieux en cas d’indisponibilité.

---

## 🌐 Endpoints API FastAPI

Toutes les routes sont documentées interactivement via Swagger UI sur `http://localhost:8000/docs` :

| Méthode | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/healthcheck` | Vérification de l’état de santé du service backend (`{"status": "ok"}`). |
| `GET` | `/api/v1/moves/{fen}` | Récupère uniquement les coups théoriques et statistiques depuis Lichess. |
| `GET` | `/api/v1/evaluate/{fen}` | Calcule l’évaluation et le meilleur coup via Stockfish. |
| `GET` | `/api/v1/board/{fen}` | Génère le rendu graphique vectoriel **SVG** de la position (`image/svg+xml`). |
| `GET` | `/api/v1/vector-search` | Interroge directement la base vectorielle Milvus (`?q=...&top_k=3`). |
| `GET` | `/api/v1/videos/{opening}` | Recherche des tutoriels YouTube pertinents pour une ouverture donnée. |
| `GET` | `/api/v1/analyze/{fen}` | **Endpoint principal de l’agent LangGraph** : orchestre Lichess, Milvus, YouTube, Stockfish, le Coach LLM et sauvegarde dans MongoDB. |
| `GET` | `/api/v1/history` | Retourne les dernières analyses archivées dans MongoDB (`?limit=10`). |

---

## 🖥️ Interface Web Interactive (Angular)

L’interface frontend (`ffe/frontend/`) est servie par **Nginx** (`http://localhost:4200`) avec redirection transparente des appels `/api/` vers le conteneur backend :

- **Échiquier interactif :** déplacement des pièces à la souris avec mise à jour en temps réel de la chaîne **FEN**, boutons *Nouvelle partie* et *Retourner*.
- **Menu de positions de démonstration :** sélection en un clic parmi **7 positions calibrées** (positions théoriques d’ouvertures et situations tactiques hors théorie).
- **Panneau d’analyse dynamique :**
  - badge d’état indiquant la branche empruntée par LangGraph (*Position théorique* vs *Hors théorie*) ;
  - carte **Conseil du Coach IA** rédigée en français ;
  - tableau statistique Lichess avec barres visuelles de répartition Blancs / Nuls / Noirs ;
  - fiches stratégiques **Wikichess RAG** avec score de pertinence et lecteurs vidéo **YouTube** intégrés (`<iframe>` sécurisé via `DomSanitizer`).

---

## 📁 Structure du projet

```text
Projet_13/
└── ffe/
    ├── backend/
    │   ├── app/
    │   │   ├── agent/
    │   │   │   ├── state.py              # État partagé ChessAgentState (LangGraph)
    │   │   │   └── graph.py              # Graphe décisionnel et nœuds de traitement
    │   │   ├── api/
    │   │   │   └── v1/
    │   │   │       └── endpoints.py      # Routes FastAPI (/analyze, /moves, /evaluate, /history...)
    │   │   ├── schemas/
    │   │   │   └── chess.py              # Modèles Pydantic de validation et réponses
    │   │   ├── services/
    │   │   │   ├── chess_utils.py        # Validation FEN (python-chess)
    │   │   │   ├── lichess_service.py    # Client asynchrone Lichess Opening Explorer
    │   │   │   ├── stockfish_service.py  # Interface moteur Stockfish
    │   │   │   ├── rag_service.py        # Recherche vectorielle Milvus + Qwen3-Embedding
    │   │   │   ├── youtube_service.py    # Client YouTube Data API v3
    │   │   │   ├── llm_service.py        # Synthèse pédagogique LLM
    │   │   │   └── mongo_service.py      # Persistance asynchrone MongoDB (motor)
    │   │   └── main.py                   # Point d'entrée FastAPI
    │   ├── data/
    │   │   └── wikichess_openings.json   # Corpus d'ouvertures d'échecs (Wikichess)
    │   ├── scripts/
    │   │   └── ingest_wikichess.py       # Script de chunking, embedding et indexation Milvus
    │   ├── Dockerfile                    # Image Python 3.11 + uv + Stockfish
    │   ├── pyproject.toml                # Dépendances Python
    │   └── uv.lock                       # Verrouillage déterministe des paquets
    ├── frontend/
    │   ├── src/app/
    │   │   ├── models/chess.models.ts    # Interfaces TypeScript alignées sur FastAPI
    │   │   ├── services/chess-agent.service.ts # Client HTTP Angular
    │   │   ├── app.ts                    # Logique échiquier & positions de démonstration
    │   │   ├── app.html                  # Interface utilisateur deux colonnes
    │   │   └── app.css                   # Feuille de style
    │   ├── Dockerfile                    # Build multi-étapes Node + Nginx
    │   ├── nginx.conf                    # Configuration SPA & reverse-proxy /api/
    │   └── proxy.conf.json               # Proxy de développement local
    ├── docker-compose.yml                # Orchestration Milvus, MongoDB, Backend et Frontend
    ├── .env                              # Variables d'environnement et clés API (non versionné)
    └── README.md                         # Documentation du projet
```

### Fichiers principaux

| Fichier | Rôle |
|---|---|
| `ffe/docker-compose.yml` | Orchestration complète des 4 conteneurs (`milvus`, `mongodb`, `backend`, `frontend`) |
| `backend/app/agent/graph.py` | Définition du workflow conditionnel **LangGraph** |
| `backend/scripts/ingest_wikichess.py` | Ingestion et vectorisation du corpus Wikichess dans **Milvus** |
| `backend/app/services/rag_service.py` | Moteur de recherche sémantique vectorielle |
| `backend/app/services/mongo_service.py` | Archivage et lecture de l’historique des analyses dans **MongoDB** |
| `backend/app/api/v1/endpoints.py` | Exposition des 8 endpoints REST FastAPI |
| `frontend/src/app/app.ts` | Contrôleur principal de l’interface Angular et des scénarios de démonstration |

---

## 📦 Installation et déploiement Docker

### Prérequis

- **Docker** et **Docker Compose v2** ;
- Clés API valides (Lichess, YouTube Data API v3, fournisseur LLM).

### 1. Cloner le dépôt et se placer dans le répertoire du projet

```bash
git clone https://github.com/lealjo27/Projet13.git
cd Projet13/ffe
```

### 2. Démarrer l’ensemble de la stack avec Docker Compose

```bash
docker compose up --build -d
```

> [!NOTE]
> Au premier démarrage, Milvus initialise son stockage interne (`start_period: 60s`). Vérifiez que tous les conteneurs sont actifs et sains (`healthy`) via `docker compose ps`.

### 3. Indexer le corpus Wikichess dans Milvus (première installation uniquement)

```bash
docker exec -it ffe_backend python /app/scripts/ingest_wikichess.py
```

Le script télécharge le modèle `Qwen/Qwen3-Embedding-0.6B` (mis en cache dans le volume `ffe_huggingface_cache`) et indexe les **12 vecteurs** dans la collection `wikichess_openings`.

### 4. Accéder aux interfaces

- **Application Web Angular :** `http://localhost:4200`
- **Documentation interactive API (Swagger) :** `http://localhost:8000/docs`

---

## ⚙️ Configuration

Créer un fichier `.env` à la racine du dossier `ffe/` (protégé par `chmod 600 .env`) :

```env
# Ports exposés
BACKEND_PORT=8000
FRONTEND_PORT=4200
MONGO_PORT=27017

# Connexion Milvus (réseau interne Docker)
MILVUS_HOST=milvus
MILVUS_PORT=19530

# Connexion MongoDB (réseau interne Docker)
MONGO_URI=mongodb://mongodb:27017
MONGO_DB_NAME=ffe_chess

# Clés API externes
LICHESS_API_TOKEN=votre_token_lichess_ici
YOUTUBE_API_KEY=votre_cle_youtube_data_v3_ici
GROQ_API_KEY=votre_cle_api_llm_ici
```

---

## ▶️ Scénarios de démonstration

L’application intègre un menu déroulant permettant de tester immédiatement les deux branches décisionnelles de l’agent **LangGraph** :

### 1. Branche Théorique (`Lichess` + `RAG Milvus` + `YouTube` + `Coach LLM`)

- **Défense Sicilienne (`1. e4 c5`) :**
  - **FEN :** `rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2`
  - **Comportement attendu :** identification de l’ouverture `B20 - Sicilian Defense`, affichage des coups principaux (`Nf3`, `Nc3`, `c3`), restitution des plans stratégiques sur la case `d4` depuis Milvus et chargement de 3 tutoriels YouTube intégrés.
- **Partie Espagnole / Ruy Lopez :**
  - **FEN :** `r1bqk2r/pppp1ppp/2n2n2/4p3/1bB1P3/2N2N2/PPPP1PPP/R1BQ1RK1 w kq - 1 8`
  - **Comportement attendu :** transition vers le milieu de jeu théorique avec statistiques maîtres et explication stratégique du Coach IA.

### 2. Branche Hors Théorie (`Stockfish` + `Coach LLM`)

- **Mat du Berger en 1 coup (`Qxf7#`) :**
  - **FEN :** `r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4`
  - **Comportement attendu :** bascule automatique du badge vers **Position hors théorie (Stockfish)**, détection immédiate `Mat en 1` avec le meilleur coup `h5f7` et conseil tactique du Coach IA.
- **Finale technique de pions :**
  - **FEN :** `8/5pk1/6p1/3P3p/8/5P2/5KPP/8 w - - 0 35`
  - **Comportement attendu :** évaluation en centipawns de l’avantage du pion passé blanc et recommandation du plan de poussée.

### 3. Vérification de la persistance (Volumes Docker & MongoDB)

```bash
# Consulter les dernières analyses enregistrées dans MongoDB
docker exec -it ffe_mongodb mongosh ffe_chess --quiet --eval "db.analyses_history.find({}, {_id: 0, fen: 1, source: 1, created_at: 1}).sort({created_at: -1}).limit(5).pretty()"

# Vérifier la conservation des données après recréation des conteneurs
docker compose down && docker compose up -d
```

---

## 🔐 Sécurité et bonnes pratiques

- **Isolation des secrets :** toutes les clés API (`LICHESS_API_TOKEN`, `YOUTUBE_API_KEY`, `GROQ_API_KEY`) sont injectées via `.env` et exclues du dépôt Git via `.gitignore`.
- **Reproductibilité des builds :** versions d’images Docker explicitement figées (`python:3.11.10-slim`, `milvusdb/milvus:v2.4.15`, `mongo:7.0`, `nginx:1.27.3-alpine`) et verrouillage des dépendances Python avec `uv.lock`.
- **Protection XSS côté Frontend :** assainissement explicite des URLs d’intégration vidéo (`embed_url`) via le service Angular `DomSanitizer`.
- **Résilience aux quotas et pannes réseau :** timeouts HTTP configurés sur Lichess, YouTube et le LLM, gestion dédiée des erreurs `429` (quotas dépassés) et dégradation gracieuse si un service secondaire est indisponible.

> [!IMPORTANT]
> Ce projet a été conçu dans un cadre pédagogique pour la Fédération Française des Échecs. Veillez à respecter les quotas journaliers de l’API YouTube Data v3 (`10 000` unités/jour) et les conditions d’utilisation de l’API Lichess.

---

## ⚠️ Limites

- Le corpus RAG Wikichess actuel couvre un socle ciblé d’ouvertures majeures (`12` chunks vectorisés) et gagnerait à être étendu à l’ensemble des codes ECO et aux finales théoriques.
- L’agent fonctionne actuellement en mode *stateless* par position FEN : il n’analyse pas encore l’enchaînement complet d’une partie entière au format PGN coup par coup avec mémoire conversationnelle multi-tours.
- L’application ne comporte pas encore de système d’authentification utilisateur pour isoler l’historique MongoDB par joueur.

---

## 🔭 Perspectives

- **Mémoire conversationnelle LangGraph :** intégrer `langgraph-checkpoint-mongodb` afin de permettre au joueur de poser des questions de suivi en langage naturel sur la position en cours.
- **Analyse complète de parties PGN :** permettre l’import de fichiers PGN pour détecter automatiquement les imprécisions, erreurs et gaffes sur toute une partie.
- **Enrichissement du corpus RAG :** automatiser l’ingestion d’un corpus élargi de théorie des ouvertures, milieux de jeu et finales dans Milvus.
- **Cache API distribué :** mettre en cache les réponses fréquentes de Lichess et YouTube dans MongoDB avec un index TTL pour réduire la latence et économiser les quotas API.
- **Tests automatisés & CI/CD :** ajouter une suite de tests unitaires et d’intégration (`pytest`) exécutée automatiquement via GitHub Actions.

---

## 👤 Auteur

**Jo — [@lealjo27](https://github.com/lealjo27)**

Projet réalisé dans le cadre de la formation **AI Engineer OpenClassrooms**.

<p align="center">
  <a href="https://github.com/lealjo27">
    <img src="https://img.shields.io/badge/GitHub-Projet%2013-181717?style=for-the-badge&logo=github" alt="GitHub Projet 13"/>
  </a>
  <a href="http://localhost:8000/docs">
    <img src="https://img.shields.io/badge/FastAPI-Swagger%20Docs-009688?style=for-the-badge&logo=fastapi" alt="Swagger Docs"/>
  </a>
  <a href="http://localhost:4200">
    <img src="https://img.shields.io/badge/Angular-Interface%20Web-DD0031?style=for-the-badge&logo=angular" alt="Interface Angular"/>
  </a>
</p>