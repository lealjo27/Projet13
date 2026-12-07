from urllib.parse import unquote
import chess
import chess.svg
from fastapi import HTTPException


def validate_fen(fen: str) -> str:
    clean_fen = unquote(unquote(fen)).strip()
    try:
        board = chess.Board(clean_fen)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"FEN invalide ({clean_fen!r}) : {exc}")

    if not board.is_valid():
        raise HTTPException(status_code=400, detail="Position d'échecs illégale.")

    return board.fen()


def render_board_svg(fen: str, size: int = 400) -> str:
    clean_fen = validate_fen(fen)
    board = chess.Board(clean_fen)
    return chess.svg.board(board=board, size=size)
