import html
import os
from fastapi import HTTPException
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from app.schemas.chess import VideoItem, VideoSearchResponse


class YouTubeService:
    YOUTUBE_API_SERVICE_NAME = "youtube"
    YOUTUBE_API_VERSION = "v3"

    @classmethod
    def search_opening_videos(cls, opening: str, max_results: int = 3) -> VideoSearchResponse:
        api_key = os.getenv("YOUTUBE_API_KEY")
        if not api_key:
            raise HTTPException(
                status_code=500,
                detail="Clé API YouTube manquante (vérifiez YOUTUBE_API_KEY dans .env)."
            )

        # 1. Construction d'une requête de recherche intelligente
        clean_opening = opening.strip()
        search_query = f"{clean_opening} chess opening tutorial explanation"

        try:
            # 2. Initialisation du client officiel Google API
            youtube = build(
                cls.YOUTUBE_API_SERVICE_NAME,
                cls.YOUTUBE_API_VERSION,
                developerKey=api_key,
            )

            # 3. Appel à l'endpoint search.list avec filtres de qualité
            request = youtube.search().list(
                part="snippet",
                q=search_query,
                type="video",               # Uniquement des vidéos (pas de chaînes ni playlists)
                videoEmbeddable="true",     # Uniquement les vidéos autorisées en streaming intégré
                order="relevance",          # Tri par pertinence
                maxResults=max_results,
            )
            response = request.execute()

        except HttpError as exc:
            if exc.resp.status == 403:
                raise HTTPException(
                    status_code=429,
                    detail="Quota API YouTube dépassé ou accès refusé (403)."
                )
            raise HTTPException(
                status_code=502,
                detail=f"Erreur API YouTube ({exc.resp.status}) : {exc.reason}"
            )
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Erreur inattendue lors de la recherche YouTube : {str(exc)}"
            )

        # 4. Extraction et nettoyage des métadonnées
        videos: list[VideoItem] = []
        for item in response.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            snippet = item.get("snippet", {})
            if not video_id:
                continue

            thumbnails = snippet.get("thumbnails", {})
            thumb_url = (
                thumbnails.get("high", {}).get("url")
                or thumbnails.get("medium", {}).get("url")
                or thumbnails.get("default", {}).get("url")
                or ""
            )

            videos.append(
                VideoItem(
                    video_id=video_id,
                    title=html.unescape(snippet.get("title", "")),
                    channel_title=snippet.get("channelTitle", ""),
                    published_at=snippet.get("publishedAt", ""),
                    thumbnail_url=thumb_url,
                    watch_url=f"https://www.youtube.com/watch?v={video_id}",
                    embed_url=f"https://www.youtube.com/embed/{video_id}",
                )
            )

        return VideoSearchResponse(
            opening=clean_opening,
            search_query=search_query,
            videos=videos,
        )