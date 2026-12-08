# ♟️ Assistant IA d’Analyse Échiquéenne (FFE Chess Agent)

<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" alt="Python" width="50" height="50"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/fastapi/fastapi-original.svg" alt="FastAPI" width="50" height="50"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/angular/angular-original.svg" alt="Angular" width="50" height="50"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/mongodb/mongodb-original.svg" alt="MongoDB" width="50" height="50"/>
  <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/docker/docker-original.svg" alt="Docker" width="50" height="50"/>
</p>

<p align="center"><strong>Projet 13 — Formation AI Engineer OpenClassrooms</strong></p>

Application web d’analyse échiquéenne : statistiques d’ouvertures Lichess, évaluation Stockfish et conseils pédagogiques en français. LangGraph choisit la stratégie d’analyse en fonction de la position.

---

## 📋 Table des matières

- [Présentation](#-présentation)
- [Fonctionnalités](#-fonctionnalités)
- [Architecture](#️-architecture)
- [Technologies utilisées](#️-technologies-utilisées)
- [Orchestration Agentique LangGraph](#-orchestration-agentique-langgraph)
- [Système RAG Vectoriel (Milvus & Wikichess)](#-système-rag-vectoriel-milvus--wikichess)
- [Stockage hybride : Milvus et MongoDB](#️-stockage-hybride--milvus-et-mongodb)
- [Endpoints API FastAPI](#-endpoints-api-fastapi)
- [Interface Web Interactive (Angular)](#️-interface-web-interactive-angular)
- [Structure du projet](#-structure-du-projet)
- [Installation et déploiement Docker](#-installation-et-déploiement-docker)
- [Configuration](#️-configuration)
- [Scénarios de démonstration](#️-scénarios-de-démonstration)
- [Sécurité et bonnes pratiques](#-sécurité-et-bonnes-pratiques)
- [Limites](#️-limites)
- [Auteur](#-auteur)

---

## 🎯 Présentation

Dans le cadre d’un scénario pédagogique autour de la Fédération Française des Échecs (FFE), ce projet aide les joueurs à comprendre une position représentée au format **FEN** (*Forsyth–Edwards Notation*).

L’agent interroge d’abord la base des parties jouées sur **Lichess**, et non la base Masters. Si l’explorateur renvoie des coups, l’agent cherche des fiches d’ouverture dans **Milvus** et, lorsque le nom de l’ouverture est disponible, des tutoriels **YouTube**. Si Lichess répond sans proposer de coup, l’agent évalue la position avec **Stockfish**. Dans les deux cas, le coach **Groq** peut produire un conseil en français et l’API tente d’archiver l’analyse dans **MongoDB**.

---

## ✅ Fonctionnalités

- Validation des positions FEN avec `python-chess` et génération d’un échiquier SVG via l’API.
- Statistiques Lichess par coup : victoires des Blancs, nulles et victoires des Noirs.
- Évaluation Stockfish en centipions ou en nombre de coups jusqu’au mat, avec le meilleur coup en notation UCI.
- Recherche de passages sur les ouvertures dans le corpus Wikichess et recherche de vidéos YouTube intégrables.
- Conseil pédagogique en français et consultation de l’historique via l’API.
- Échiquier Angular jouable au clic et menu de sept positions de démonstration.

---

## 🏗️ Architecture

### Architecture microservices (Docker Compose)

```mermaid
flowchart LR
    UI["Angular / Nginx — port hôte 4200"]
    API["FastAPI / LangGraph — port hôte 8000"]
    LIC["Lichess Opening Explorer"]
    SF["Stockfish — binaire dans le backend"]
    MIL[(Milvus)]
    MON[(MongoDB)]
    YT["YouTube Data API v3"]
    LLM["Groq API"]

    UI -->|"/api/"| API
    API --> LIC
    API --> SF
    API --> MIL
    API --> MON
    API --> YT
    API --> LLM
```

### Workflow décisionnel de l’agent LangGraph

```text
FEN validée par l’API → check_lichess
  ├─ Des coups sont disponibles → search_rag → fetch_videos ┐
  └─ Aucun coup disponible     → run_stockfish           ├─→ synthesize_coach
                                                          ↓
                              L’API tente l’archivage puis renvoie la réponse JSON
```

Une erreur lors de l’appel à Lichess peut interrompre l’analyse : elle n’équivaut pas à une réponse sans coups.

---

## 🛠️ Technologies utilisées

| Partie | Technologies |
|---|---|
| Backend | Python `3.11.10`, `uv 0.5.4`, FastAPI, Uvicorn, Pydantic |
| Orchestration et échecs | LangGraph, `python-chess`, Stockfish |
| Recherche vectorielle | Milvus `v2.4.15`, `pymilvus`, `sentence-transformers`, `Qwen/Qwen3-Embedding-0.6B` |
| Historique | MongoDB `7.0`, client asynchrone `motor` |
| Services externes | `httpx` pour Lichess et Groq, `google-api-python-client` pour YouTube |
| Interface | Angular, TypeScript, `chess.js`, Nginx `1.27.3-alpine` |
| Déploiement local | Docker Compose, réseau `ffe_network` |

---

## 🧠 Orchestration Agentique LangGraph

Le graphe est défini dans `backend/app/agent/graph.py` et son état dans `backend/app/agent/state.py`.

| Étape | Comportement |
|---|---|
| `check_lichess` | Interroge `/lichess` pour les parties standard en blitz, rapide et classique, avec les catégories Elo `2000,2200,2500`. Récupère le code ECO et le nom de l’ouverture lorsqu’ils sont fournis. |
| `decide_next_step` | Utilise `is_theoretical`, qui vaut `true` si Lichess renvoie au moins un coup. |
| `search_rag` | Cherche jusqu’à deux passages dans Milvus à partir du nom de l’ouverture, ou de la FEN si le nom manque. |
| `fetch_videos` | Recherche jusqu’à trois tutoriels intégrables si le nom de l’ouverture est disponible. |
| `run_stockfish` | Évalue la position à une profondeur de `15` par défaut. |
| `synthesize_coach` | Envoie le contexte à Groq. Le prompt demande un conseil en français d’une à deux phrases. |

---

## 🔍 Système RAG Vectoriel (Milvus & Wikichess)

1. **Ingestion** — `backend/scripts/ingest_wikichess.py` lit `backend/data/wikichess_openings.json`. Il découpe les paragraphes longs en segments de 450 caractères, avec un chevauchement de 80 caractères, et ajoute le titre, le code ECO et les coups de l’ouverture. Il encode ces textes avec `Qwen/Qwen3-Embedding-0.6B` et stocke les vecteurs normalisés dans `wikichess_openings` avec la métrique `COSINE`.
2. **Recherche** — `backend/app/services/rag_service.py` charge le modèle à la demande et le réutilise dans le même processus. Milvus classe les passages par similarité cosinus. Le premier chargement peut prendre plus de temps ; dans le graphe, si la recherche échoue ou dépasse son délai, l’analyse continue sans résultats RAG.

---

## 🗄️ Stockage hybride : Milvus et MongoDB

- **Milvus** conserve la collection vectorielle `wikichess_openings` dans le volume Compose `milvus_data`.
- **MongoDB** conserve les réponses de l’agent et leur horodatage UTC dans `ffe_chess.analyses_history`, avec le volume `mongo_data`. Une erreur d’écriture n’empêche pas l’API de renvoyer l’analyse.

Ces volumes sont conservés par `docker compose down` sans l’option `-v`.

---

## 🌐 Endpoints API FastAPI

La documentation Swagger est accessible à `http://localhost:8000/docs`.

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/api/v1/healthcheck` | Vérifie que le backend répond. |
| `GET` | `/api/v1/moves/{fen}` | Récupère les coups et statistiques de Lichess. |
| `GET` | `/api/v1/evaluate/{fen}` | Lance directement Stockfish (`?depth=15` par défaut). |
| `GET` | `/api/v1/board/{fen}` | Renvoie l’échiquier en SVG (`?size=400` par défaut). |
| `GET` | `/api/v1/vector-search` | Recherche dans Milvus (`?q=...&top_k=3`). |
| `GET` | `/api/v1/videos/{opening}` | Recherche des tutoriels YouTube (`?max_results=3` par défaut). |
| `GET` | `/api/v1/analyze/{fen}` | Exécute l’agent LangGraph, puis tente d’enregistrer l’analyse. |
| `GET` | `/api/v1/history` | Renvoie les analyses récentes (`?limit=10` par défaut). |

Pour un test manuel, collez la FEN complète dans le champ `fen` de Swagger.

---

## 🖥️ Interface Web Interactive (Angular)

- Sélectionnez une pièce puis une case de destination : `chess.js` détermine les coups légaux. Après un coup ou le chargement d’une démo, l’interface actualise la FEN et relance l’analyse.
- Le menu permet de charger sept positions. Les boutons de l’échiquier permettent de revenir à la position initiale ou de retourner le plateau.
- L’interface affiche les résultats reçus : coups et statistiques Lichess, évaluation Stockfish, conseil du coach et vidéos selon la branche et les services disponibles.
- Nginx sert les fichiers compilés à `http://localhost:4200` et transmet les requêtes `/api/` au backend. En développement, `npm start` utilise `frontend/proxy.conf.json`.

---

## 📁 Structure du projet

```text
Projet13/
├── backend/
│   ├── app/
│   │   ├── agent/                 # Graphe LangGraph et état
│   │   ├── api/v1/endpoints.py    # Routes d’analyse et d’historique
│   │   ├── schemas/chess.py       # Modèles Pydantic
│   │   ├── services/             # Validation FEN et accès aux services
│   │   └── main.py               # Application FastAPI et route de santé
│   ├── data/wikichess_openings.json
│   ├── scripts/ingest_wikichess.py
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
│   ├── src/app/                   # Échiquier, démos et client HTTP
│   ├── Dockerfile                 # Image Nginx, sans compilation Angular
│   ├── nginx.conf
│   ├── package.json
│   ├── package-lock.json
│   └── proxy.conf.json
├── .env.example
├── docker-compose.yml
└── README.md
```

### Fichiers principaux

| Fichier | Point d’entrée |
|---|---|
| `docker-compose.yml` | Définit les quatre services : `milvus`, `mongodb`, `backend`, `frontend`. |
| `backend/app/agent/graph.py` | Définit les deux branches de l’analyse. |
| `backend/scripts/ingest_wikichess.py` | Initialise ou reconstruit la collection Milvus. |
| `backend/app/api/v1/endpoints.py` | Relie les routes d’analyse aux services et à l’historique. |
| `frontend/src/app/app.ts` | Gère l’échiquier, l’appel à l’agent et les FEN de démonstration. |

---

## 📦 Installation et déploiement Docker

### Prérequis

- Git, Docker et Docker Compose v2.
- Node.js et npm pour compiler Angular avant de construire l’image Nginx. Utilisez une version de Node compatible avec le CLI verrouillé dans `frontend/package-lock.json` (par exemple Node `24.15.0` ou une version `24.x` plus récente).
- Un accès réseau pour installer les dépendances, télécharger le modèle d’embedding et joindre les API externes. Les clés YouTube et Groq sont nécessaires uniquement pour leurs fonctionnalités respectives.

### 1. Cloner le dépôt et préparer la configuration

```bash
 git clone https://github.com/lealjo27/Projet13.git
 cd Projet13
 cp .env.example .env
```

Sous PowerShell, utilisez `Copy-Item .env.example .env` à la place de `cp` si besoin. Dans `.env`, remplacez les valeurs d’exemple par vos clés ou laissez les valeurs vides pour les services que vous n’utilisez pas.

### 2. Compiler Angular puis démarrer la stack

```bash
cd frontend
npm ci
npm run build
cd ..
docker compose up --build -d
docker compose ps
```

Le Dockerfile frontend copie `frontend/dist/frontend/browser/` dans Nginx. Il ne lance pas `npm run build` : refaites la compilation avant de reconstruire l’image frontend après une modification du code Angular. Au premier lancement, Compose attend que Milvus et MongoDB soient sains avant de lancer le backend.

### 3. Indexer le corpus Wikichess dans Milvus

Une fois le backend démarré, exécutez depuis la racine :

```bash
docker compose exec backend python /app/scripts/ingest_wikichess.py
```

Le script télécharge le modèle si nécessaire et crée l’index. Il affiche le nombre de vecteurs insérés. Cette étape est requise pour le RAG lors de la première installation ou après suppression du volume Milvus. Relancer le script **remplace** la collection existante. Compose ne déclare pas de volume persistant pour le cache du modèle Hugging Face.

### 4. Accéder aux interfaces

- Application Angular : `http://localhost:4200`
- Documentation Swagger : `http://localhost:8000/docs`

---

## ⚙️ Configuration

Le fichier `.env` se place à la racine, à côté de `docker-compose.yml`. `.env.example` sert de modèle ; Compose charge `.env` pour le backend.

| Variable | Utilisation |
|---|---|
| `GROQ_API_KEY` | Active la génération des conseils du coach. |
| `YOUTUBE_API_KEY` | Active la recherche de vidéos. |
| `LICHESS_API_TOKEN` | Facultatif dans le code : l’en-tête d’autorisation n’est ajouté que si la variable est renseignée. |
| `MONGO_PORT` | Port hôte de MongoDB, `27017` par défaut. Ne modifie pas le port utilisé entre les conteneurs. |

Compose fixe `MILVUS_HOST=milvus`, `MILVUS_PORT=19530`, `MONGO_URI=mongodb://mongodb:27017` et `MONGO_DB_NAME=ffe_chess` pour le backend. Pour modifier ces valeurs avec Compose, modifiez la section `environment` du service `backend`. Les ports hôte de l’API (`8000`) et du frontend (`4200`) sont définis dans `docker-compose.yml`, pas par `BACKEND_PORT` ou `FRONTEND_PORT`.

---

## ▶️ Scénarios de démonstration

Les FEN ci-dessous correspondent aux positions du menu Angular. Les données Lichess et les suggestions vidéo peuvent varier.

### 1. Branche théorique (`Lichess` + `RAG Milvus` + `YouTube` + `Coach LLM`)

| Démo | FEN |
|---|---|
| Défense Sicilienne (`1. e4 c5`) | `rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2` |
| Partie Espagnole / Ruy Lopez | `r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3` |

Sélectionnez une ouverture dans le menu. Si Lichess propose des coups, vérifiez `source: lichess` et les statistiques associées. Vérifiez ensuite les passages RAG après indexation, puis les vidéos et le conseil si les clés sont configurées.

### 2. Branche hors théorie et test direct de Stockfish

| Démo | FEN |
|---|---|
| Coup hors théorie (Stockfish) | `rnbqkbnr/ppppppp1/8/7p/P7/R7/1PPPPPPP/1NBQKBNR b Kkq - 1 2` |
| Mat du Berger en un coup | `r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4` |
| Finale Roi + Pion (Opposition) | `8/8/4k3/8/4P3/4K3/8/8 w - - 0 1` |

Pour montrer le routage, sélectionnez **Coup hors théorie** : si Lichess répond sans coup, l’analyse renvoie `source: stockfish`. Pour tester le moteur sans dépendre de Lichess, utilisez **`GET /api/v1/evaluate/{fen}`** dans Swagger avec le **Mat du Berger**. Le résultat attendu est un mat en un avec `h5f7` (`Qxf7#`). Utilisez la même route pour tester la finale.

### 3. Vérification de la persistance (Volumes Docker & MongoDB)

1. Lancez une analyse via l’interface ou `GET /api/v1/analyze/{fen}`.
2. Consultez `GET /api/v1/history?limit=5` dans Swagger et repérez le résultat par sa FEN ou son horodatage.
3. Recréez les conteneurs sans supprimer les volumes, puis consultez à nouveau l’historique :

```bash
docker compose down
docker compose up -d
```

---

## 🔐 Sécurité et bonnes pratiques

- Gardez les clés dans `.env`, ignoré par Git. Ne copiez aucune clé réelle dans `.env.example`.
- Les dépendances sont verrouillées par `backend/uv.lock` et `frontend/package-lock.json`. Le fichier Compose est prévu pour un usage local : il publie notamment les ports des bases, et l’API ne comporte pas d’authentification utilisateur. N’exposez pas cette configuration directement sur Internet.
- Le frontend utilise `bypassSecurityTrustResourceUrl()` pour permettre l’intégration des vidéos. Cette méthode marque l’URL reçue du backend comme fiable ; elle ne la valide pas.
- Les échecs de recherche RAG ou YouTube peuvent laisser ces résultats vides. En revanche, une erreur Lichess peut arrêter l’analyse, y compris en cas de limite de requêtes.

---

## ⚠️ Limites

- Le corpus RAG se concentre sur une sélection d’ouvertures ; il ne couvre pas toutes les ouvertures ni les finales.
- Le temps de réponse dépend notamment du premier chargement du modèle et des services externes. L’évaluation Stockfish dépend de la profondeur de calcul.
- L’agent analyse une FEN à la fois. Il ne propose ni import de partie PGN complète ni mémoire conversationnelle.
- L’historique n’est pas séparé par joueur. Le libellé Angular « Masters / 2000+ » ne correspond pas à la source réelle : le backend utilise la base des parties Lichess avec les catégories Elo indiquées plus haut.

---

## 👤 Auteur

**Jo — @lealjo27**

Projet réalisé dans le cadre de la formation **AI Engineer OpenClassrooms**.