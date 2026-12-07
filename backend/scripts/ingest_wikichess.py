import json
import os
from pathlib import Path
from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer

# 1. Paramètres de connexion à Milvus (sur le réseau Docker)
MILVUS_HOST = os.getenv("MILVUS_HOST", "milvus")
MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")
MILVUS_URI = f"http://{MILVUS_HOST}:{MILVUS_PORT}"

COLLECTION_NAME = "wikichess_openings"
MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"


def chunk_text(text: str, chunk_size: int = 450, overlap: int = 80) -> list[str]:
    """Découpe un texte en paragraphes ou morceaux avec un léger chevauchement."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    for para in paragraphs:
        if len(para) <= chunk_size:
            chunks.append(para)
        else:
            start = 0
            while start < len(para):
                end = start + chunk_size
                chunks.append(para[start:end].strip())
                start += chunk_size - overlap
    return chunks


def main():
    # Étape A : Lecture du fichier JSON
    data_path = Path("/app/data/wikichess_openings.json")
    print(f"1. Lecture des données depuis {data_path}...")
    with open(data_path, "r", encoding="utf-8") as f:
        openings = json.load(f)

    # Étape B : Découpage en chunks enrichis
    documents = []
    for opening in openings:
        chunks = chunk_text(opening["content"])
        for chunk in chunks:
            enriched_text = f"{opening['title']} ({opening['eco']} - {opening['moves']}) : {chunk}"
            documents.append({
                "title": opening["title"],
                "eco": opening["eco"],
                "moves": opening["moves"],
                "text": enriched_text,
            })

    # Étape C : Calcul des vecteurs (embeddings)
    print(f"2. {len(documents)} morceaux créés. Chargement du modèle {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    texts = [doc["text"] for doc in documents]
    embeddings = model.encode(texts, normalize_embeddings=True)
    dimension = embeddings.shape[1]
    print(f"   Vecteurs calculés (dimension = {dimension}).")

    # Étape D : Envoi dans Milvus
    print(f"3. Connexion à Milvus ({MILVUS_URI})...")
    client = MilvusClient(uri=MILVUS_URI)

    # Si la collection existe déjà, on la supprime pour repartir à neuf
    if client.has_collection(collection_name=COLLECTION_NAME):
        client.drop_collection(collection_name=COLLECTION_NAME)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        dimension=dimension,
        metric_type="COSINE",
        auto_id=True,
    )

    records = [
        {
            "vector": vector.tolist(),
            "title": doc["title"],
            "eco": doc["eco"],
            "moves": doc["moves"],
            "text": doc["text"],
        }
        for doc, vector in zip(documents, embeddings)
    ]

    res = client.insert(collection_name=COLLECTION_NAME, data=records)
    print(f"4. Terminé ! {res['insert_count']} vecteurs indexés dans '{COLLECTION_NAME}'.")


if __name__ == "__main__":
    main()