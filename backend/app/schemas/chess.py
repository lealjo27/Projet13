from typing import List, Optional
from pydantic import BaseModel


class TheoreticalMove(BaseModel):
    uci: str           # Notation universelle du coup (ex: "e2e4")
    san: str           # Notation algébrique standard (ex: "e4")
    white_wins: int    # Nombre de parties gagnées par les Blancs
    draws: int         # Nombre de parties nulles
    black_wins: int    # Nombre de parties gagnées par les Noirs
    total_games: int   # Somme des trois chiffres précédents


class MovesResponse(BaseModel):
    fen: str                              # La position demandée
    is_theoretical: bool                  # True si au moins un coup existe dans Lichess
    opening_name: Optional[str] = None    # Nom de l'ouverture (ex: "C20 - King's Pawn Game")
    moves: List[TheoreticalMove]          # La liste des coups théoriques trouvés

class EvaluationResponse(BaseModel):
    fen: str
    evaluation_type: str             # "cp" (centipawns) ou "mate" (mat en X coups)
    value: int                       # Le score numérique
    best_move: Optional[str] = None  # Le meilleur coup suggéré par Stockfish

class OpeningChunk(BaseModel):
    score: float       # Score de proximité (entre 0 et 1, plus c'est proche de 1, plus c'est pertinent)
    title: str         # Nom de l'ouverture (ex: "Défense Sicilienne")
    eco: str           # Code ECO (ex: "B20")
    moves: str         # Coups principaux (ex: "1. e4 c5")
    text: str          # Le paragraphe explicatif retrouvé dans Milvus


class VectorSearchResponse(BaseModel):
    query: str                    # La question posée par l'utilisateur
    results: List[OpeningChunk]   # Les meilleurs morceaux retrouvés
    
class AnalysisResponse(BaseModel):
    fen: str
    source: str  # "lichess" ou "stockfish"
    lichess_result: Optional[MovesResponse] = None
    stockfish_result: Optional[EvaluationResponse] = None
    rag_results: Optional[List[OpeningChunk]] = None
    videos: Optional[List["VideoItem"]] = None  # Liste des vidéos YouTube pertinentes
    coach_explanation: Optional[str] = None

class VideoItem(BaseModel):
    video_id: str        # Identifiant unique YouTube (ex: "dQw4w9WgXcQ")
    title: str           # Titre de la vidéo
    channel_title: str   # Nom de la chaîne YouTube
    published_at: str    # Date de publication
    thumbnail_url: str   # URL de la miniature haute qualité
    watch_url: str       # Lien direct vers YouTube (https://www.youtube.com/watch?v=...)
    embed_url: str       # Lien pour lecteur intégré / streaming (https://www.youtube.com/embed/...)


class VideoSearchResponse(BaseModel):
    opening: str               # L'ouverture demandée par l'utilisateur
    search_query: str          # La requête optimisée envoyée à YouTube
    videos: List[VideoItem]    # Liste des vidéos pertinentes trouvées
