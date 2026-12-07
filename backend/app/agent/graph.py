import asyncio
from langgraph.graph import StateGraph, END
from app.agent.state import ChessAgentState
from app.services.lichess_service import LichessService
from app.services.stockfish_service import StockfishService
from app.services.rag_service import RagService
from app.services.youtube_service import YouTubeService
from app.services.llm_service import LLMService


# --- NŒUD 1 : Vérifier dans Lichess ---
async def check_lichess_node(state: ChessAgentState) -> dict:
    lichess_data = await LichessService.get_theoretical_moves(state["fen"])
    return {
        "lichess_result": lichess_data,
        "source": "lichess",
    }


# --- AIGUILLAGE : Théorique (RAG) ou Hors-théorie (Stockfish) ? ---
def decide_next_step(state: ChessAgentState) -> str:
    lichess_data = state.get("lichess_result")
    if lichess_data and lichess_data.is_theoretical:
        return "search_rag"
    return "run_stockfish"


# --- NŒUD 2A : Chercher les explications d'ouverture dans Milvus ---
async def search_rag_node(state: ChessAgentState) -> dict:
    lichess_data = state.get("lichess_result")
    query = lichess_data.opening_name if (lichess_data and lichess_data.opening_name) else state["fen"]
    try:
        rag_hits = await asyncio.wait_for(
            asyncio.to_thread(RagService.search_opening, query=query, top_k=2),
            timeout=5.0,
        )
        return {"rag_results": rag_hits}
    except Exception:
        return {"rag_results": []}


# --- NŒUD 2B : Calculer avec Stockfish ---
async def run_stockfish_node(state: ChessAgentState) -> dict:
    stockfish_data = await asyncio.to_thread(StockfishService.evaluate_position, state["fen"])
    return {
        "stockfish_result": stockfish_data,
        "source": "stockfish",
    }


# --- NŒUD 3A : Vidéos YouTube avec timeout anti-blocage ---
async def fetch_videos_node(state: ChessAgentState) -> dict:
    lichess_data = state.get("lichess_result")
    opening_name = lichess_data.opening_name if lichess_data else None

    if opening_name and " - " in opening_name:
        opening_name = opening_name.split(" - ", 1)[1]

    if not opening_name:
        return {"videos": []}

    try:
        video_response = await asyncio.wait_for(
            asyncio.to_thread(
                YouTubeService.search_opening_videos,
                opening=opening_name,
                max_results=3,
            ),
            timeout=4.0,
        )
        return {"videos": video_response.videos}
    except Exception:
        return {"videos": []}


# --- NŒUD FINAL : Synthèse pédagogique LLM ---
async def synthesize_coach_node(state: ChessAgentState) -> dict:
    explanation = await LLMService.generate_coach_explanation(
        fen=state["fen"],
        source=state.get("source", "lichess"),
        lichess_result=state.get("lichess_result"),
        stockfish_result=state.get("stockfish_result"),
        rag_results=state.get("rag_results"),
    )
    return {"coach_explanation": explanation}


# --- ASSEMBLAGE DU GRAPHE ---
workflow = StateGraph(ChessAgentState)

workflow.add_node("check_lichess", check_lichess_node)
workflow.add_node("search_rag", search_rag_node)
workflow.add_node("run_stockfish", run_stockfish_node)
workflow.add_node("fetch_videos", fetch_videos_node)
workflow.add_node("synthesize_coach", synthesize_coach_node)

workflow.set_entry_point("check_lichess")

workflow.add_conditional_edges(
    "check_lichess",
    decide_next_step,
    {
        "search_rag": "search_rag",
        "run_stockfish": "run_stockfish",
    },
)

workflow.add_edge("search_rag", "fetch_videos")
workflow.add_edge("fetch_videos", "synthesize_coach")
workflow.add_edge("run_stockfish", "synthesize_coach")
workflow.add_edge("synthesize_coach", END)

chess_agent = workflow.compile()