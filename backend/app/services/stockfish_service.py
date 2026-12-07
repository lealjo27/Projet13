import os
from stockfish import Stockfish
from fastapi import HTTPException
from app.schemas.chess import EvaluationResponse


class StockfishService:
    # Chemin standard du binaire Stockfish sous Debian/Ubuntu
    STOCKFISH_PATH = os.getenv("STOCKFISH_PATH", "/usr/games/stockfish")

    @classmethod
    def evaluate_position(cls, fen: str, depth: int = 15) -> EvaluationResponse:
        try:
            # 1. Initialisation du moteur Stockfish avec la profondeur demandée
            engine = Stockfish(
                path=cls.STOCKFISH_PATH,
                depth=depth,
                parameters={"Threads": 2, "Hash": 128}
            )

            # 2. On charge la position FEN sur l'échiquier du moteur
            engine.set_fen_position(fen)

            # 3. On récupère l'évaluation (centipawns ou mat) et le meilleur coup
            eval_data = engine.get_evaluation()
            best_move = engine.get_best_move()

            # 4. On retourne notre réponse structurée
            return EvaluationResponse(
                fen=fen,
                evaluation_type=eval_data["type"],  # "cp" ou "mate"
                value=eval_data["value"],
                best_move=best_move,
            )

        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Erreur lors de l'analyse Stockfish : {str(exc)}"
            )