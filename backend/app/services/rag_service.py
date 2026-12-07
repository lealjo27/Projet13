import os
from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer
import torch

MILVUS_HOST = os.getenv("MILVUS_HOST", "milvus")
MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")
MILVUS_URI = f"http://{MILVUS_HOST}:{MILVUS_PORT}"

COLLECTION_NAME = "wikichess_openings"
MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


class RagService:
    _model = None
    _client = None

    @classmethod
    def get_model(cls) -> SentenceTransformer:
        """Charge le modèle d'embedding une seule fois et le garde en cache."""
        if cls._model is None:
            cls._model = SentenceTransformer(MODEL_NAME, model_kwargs={"dtype": torch.float32},)
        return cls._model

    @classmethod
    def get_client(cls) -> MilvusClient:
        """Initialise la connexion à Milvus une seule fois."""
        if cls._client is None:
            cls._client = MilvusClient(uri=MILVUS_URI)
        return cls._client

    @classmethod
    def search_opening(cls, query: str, top_k: int = 3) -> list[dict]:
        """Transforme la requête en vecteur et cherche les passages les plus proches."""
        model = cls.get_model()
        client = cls.get_client()

        # 1. Vectorisation de la question utilisateur
        query_vector = model.encode([query], normalize_embeddings=True)[0].tolist()

        # 2. Recherche vectorielle dans Milvus
        results = client.search(
            collection_name=COLLECTION_NAME,
            data=[query_vector],
            limit=top_k,
            output_fields=["title", "eco", "moves", "text"],
        )

        # 3. Mise en forme des résultats trouvés
        hits = []
        for match in results[0]:
            entity = match["entity"]
            hits.append({
                "score": round(float(match["distance"]), 4),
                "title": entity.get("title"),
                "eco": entity.get("eco"),
                "moves": entity.get("moves"),
                "text": entity.get("text"),
            })

        return hits