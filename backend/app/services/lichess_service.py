import httpx
from fastapi import HTTPException
from app.schemas.chess import MovesResponse, TheoreticalMove
import os



class LichessService:
    # Adresse de l'API d'exploration d'ouvertures de Lichess
    BASE_URL = "https://explorer.lichess.ovh/lichess"

    @classmethod
    async def get_theoretical_moves(cls, fen: str) -> MovesResponse:
        # 1. Paramètres envoyés à Lichess (parties standards, cadences classiques, joueurs > 2000 Elo)
        params = {
            "fen": fen,
            "variant": "standard",
            "speeds": "blitz,rapid,classical",
            "ratings": "2000,2200,2500",
        }
        token = os.getenv("LICHESS_API_TOKEN")
        headers = {
            "User-Agent": "FFE-Chess-Agent/1.0"
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
            
        # 2. Appel réseau avec gestion du timeout (5s) et des erreurs
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(cls.BASE_URL, params=params, headers=headers)

            if response.status_code == 429:
                raise HTTPException(
                    status_code=429,
                    detail="Limite de requêtes Lichess atteinte. Réessayez dans quelques secondes."
                )

            response.raise_for_status()
            data = response.json()

        except httpx.TimeoutException:
            raise HTTPException(status_code=504, detail="Lichess met trop de temps à répondre.")
        except httpx.RequestError as exc:
            raise HTTPException(status_code=502, detail=f"Erreur réseau avec Lichess : {exc}")

        # 3. Transformation des coups reçus dans notre format TheoreticalMove
        moves = []
        for m in data.get("moves", []):
            moves.append(
                TheoreticalMove(
                    uci=m["uci"],
                    san=m["san"],
                    white_wins=m["white"],
                    draws=m["draws"],
                    black_wins=m["black"],
                    total_games=m["white"] + m["draws"] + m["black"],
                )
            )

        # 4. Récupération du nom de l'ouverture si Lichess le fournit
        opening = data.get("opening")
        opening_name = f"{opening['eco']} - {opening['name']}" if opening else None

        # 5. On retourne la réponse structurée
        return MovesResponse(
            fen=fen,
            is_theoretical=len(moves) > 0,
            opening_name=opening_name,
            moves=moves,
        )