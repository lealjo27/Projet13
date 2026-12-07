from typing import List, Optional, TypedDict
from app.schemas.chess import MovesResponse, EvaluationResponse, OpeningChunk, VideoItem


class ChessAgentState(TypedDict):
    # 1. L'entrée de départ
    fen: str

    # 2. Les résultats intermédiaires
    lichess_result: Optional[MovesResponse]
    stockfish_result: Optional[EvaluationResponse]
    rag_results: Optional[List[OpeningChunk]]
    coach_explanation: Optional[str]
    videos: Optional[List[VideoItem]]

    # 3. Quel outil principal a analysé la position ("lichess" ou "stockfish")
    source: Optional[str]