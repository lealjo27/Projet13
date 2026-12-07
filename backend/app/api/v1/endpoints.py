import chess
import chess.svg
from fastapi.responses import Response
from fastapi import APIRouter
from app.schemas.chess import MovesResponse, EvaluationResponse, AnalysisResponse, VectorSearchResponse, VideoSearchResponse
from app.services.youtube_service import YouTubeService
from app.services.rag_service import RagService
from app.services.chess_utils import validate_fen
from app.services.lichess_service import LichessService
from app.services.stockfish_service import StockfishService
from app.agent.graph import chess_agent
from app.services.mongo_service import MongoService

# On crée un groupe de routes préfixé par /api/v1
router = APIRouter(prefix="/api/v1", tags=["Chess"])


@router.get("/moves/{fen:path}", response_model=MovesResponse)
async def get_theoretical_moves(fen: str):
    # 1. On vérifie que la FEN reçue est valide grâce à python-chess
    valid_fen = validate_fen(fen)

    # 2. On appelle notre service Lichess pour récupérer les coups théoriques
    return await LichessService.get_theoretical_moves(valid_fen)

# --- NOUVELLE ROUTE POUR STOCKFISH ---
@router.get("/evaluate/{fen:path}", response_model=EvaluationResponse)
def evaluate_position(fen: str, depth: int = 15):
    # 1. On valide la position FEN avec python-chess
    valid_fen = validate_fen(fen)

    # 2. On demande à Stockfish d'évaluer la position
    return StockfishService.evaluate_position(valid_fen, depth=depth)

# --- NOUVELLE ROUTE AUTOMATIQUE ---
@router.get("/analyze/{fen:path}", response_model=AnalysisResponse)
async def analyze_position(fen: str):
    valid_fen = validate_fen(fen)

    initial_state = {
        "fen": valid_fen,
        "lichess_result": None,
        "stockfish_result": None,
        "rag_results": None,
        "source": None,
        "videos": None,
        "coach_explanation": None,
    }

    final_state = await chess_agent.ainvoke(initial_state)

    response_payload = AnalysisResponse(
            fen=final_state["fen"],
            source=final_state["source"],
            lichess_result=final_state["lichess_result"],
            stockfish_result=final_state["stockfish_result"],
            rag_results=final_state["rag_results"],
            coach_explanation=final_state.get("coach_explanation"),
            videos=final_state.get("videos"),
        )
    await MongoService.save_analysis(response_payload.model_dump())
    return response_payload

@router.get("/history")
async def get_analysis_history(limit: int = 10):
    items = await MongoService.get_recent_analyses(limit=limit)
    return {"count": len(items), "history": items}


# --- NOUVELLE ROUTE VISUELLE ---
@router.get("/board/{fen:path}")
def get_board_svg(fen: str, size: int = 400):
    valid_fen = validate_fen(fen)
    board = chess.Board(valid_fen)
    svg_content = chess.svg.board(board=board, size=size)
    return Response(content=svg_content, media_type="image/svg+xml")

@router.get("/vector-search", response_model=VectorSearchResponse)
def vector_search(q: str, top_k: int = 3):
    results = RagService.search_opening(query=q, top_k=top_k)
    return VectorSearchResponse(
        query=q,
        results=results,
    )
@router.get("/videos/{opening}", response_model=VideoSearchResponse)
def get_opening_videos(opening: str, max_results: int = 3):
    return YouTubeService.search_opening_videos(opening=opening, max_results=max_results)