import os
import httpx


class LLMService:
    GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
    GROQ_MODEL = "openai/gpt-oss-120b"

    @classmethod
    async def generate_coach_explanation(
        cls,
        fen: str,
        source: str,
        lichess_result=None,
        stockfish_result=None,
        rag_results: list | None = None,
    ) -> str:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Conseil IA désactivé (clé GROQ_API_KEY manquante dans .env)."

        # Construction du contexte pédagogique
        context_lines = [f"Position FEN : {fen}"]

        if source == "lichess" and lichess_result:
            opening = lichess_result.opening_name or "Ouverture théorique"
            top_moves = ", ".join(
                f"{m.san} ({m.total_games} parties)" for m in lichess_result.moves[:3]
            )
            context_lines.append(f"Ouverture : {opening}")
            context_lines.append(f"Coups principaux joués : {top_moves}")
            if rag_results:
                snippets = [
                    f"- {r.get('title', 'Ouverture')} : {r.get('text', '')[:250]}..."
                    for r in rag_results[:2]
                ]
                context_lines.append("Notes théoriques :\n" + "\n".join(snippets))

        elif stockfish_result:
            eval_str = (
                f"{stockfish_result.value / 100:+.2f} pions"
                if stockfish_result.evaluation_type == "cp"
                else f"Mat en {stockfish_result.value}"
            )
            context_lines.append(f"Évaluation Stockfish : {eval_str}")
            context_lines.append(f"Meilleur coup recommandé : {stockfish_result.best_move}")

        system_prompt = (
            "Tu es un entraîneur d'échecs pédagogue de la Fédération Française des Échecs (FFE). "
            "À partir des données fournies, rédige un conseil clair, précis et encourageant en français "
            "(1 a 2 phrases maximum) expliquant les idées stratégiques clés ou le meilleur plan à suivre."
        )

        payload = {
            "model": cls.GROQ_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "\n".join(context_lines)},
            ],
            "temperature": 0.4,
            "max_tokens": 1024,
            "reasoning_effort": "low",
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(cls.GROQ_URL, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"].strip()
        except httpx.HTTPStatusError as exc:
            return f"Service IA temporairement indisponible (HTTP {exc.response.status_code})."
        except Exception as exc:
            return f"Analyse synthétique indisponible temporairement ({type(exc).__name__})."