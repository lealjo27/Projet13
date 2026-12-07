# FFE Chess Agent — Assistant IA d'Analyse d'Échecs

Application Full-Stack d'analyse échiquéenne orchestrée par un agent **LangGraph** combinant :
- **Base d'ouvertures Lichess** (statistiques de parties et code ECO)
- **Moteur tactique Stockfish** (évaluation en centipions / mat et meilleur coup)
- **RAG sémantique Milvus** (`Qwen/Qwen3-Embedding-0.6B` sur corpus Wikichess)
- **Ressources vidéo YouTube** (tutoriels intégrés via YouTube Data API v3)
- **Synthèse pédagogique LLM** (conseils d'entraîneur en français)

## Prérequis
- Docker et Docker Compose v2
- Clés API dans un fichier `.env` à la racine du projet :
  ```env
  BACKEND_PORT=8000
  FRONTEND_PORT=4200
  MILVUS_HOST=milvus
  MILVUS_PORT=19530
  LICHESS_API_TOKEN=votre_token_lichess
  YOUTUBE_API_KEY=votre_cle_youtube
  GROQ_API_KEY=votre_cle_groq