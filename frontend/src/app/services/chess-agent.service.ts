import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Observable, of, throwError } from 'rxjs';
import { catchError, tap } from 'rxjs/operators';
import { AgentAnalysisResponse } from '../models/chess.models';

@Injectable({
  providedIn: 'root',
})
export class ChessAgentService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = '/api/v1';

  // Cache local simple pour éviter les requêtes réseau inutiles sur une position déjà analysée
  private readonly cache = new Map<string, AgentAnalysisResponse>();

  analyzePosition(fen: string): Observable<AgentAnalysisResponse> {
    const trimmedFen = fen.trim();

    if (this.cache.has(trimmedFen)) {
      return of(this.cache.get(trimmedFen)!);
    }

    const encodedFen = encodeURIComponent(trimmedFen);
    return this.http
      .get<AgentAnalysisResponse>(`${this.apiUrl}/analyze/${encodedFen}`)
      .pipe(
        tap((response) => this.cache.set(trimmedFen, response)),
        catchError((error: HttpErrorResponse) => this.handleError(error))
      );
  }

  private handleError(error: HttpErrorResponse): Observable<never> {
    let message = "Impossible de joindre l'agent IA. Vérifiez que le backend tourne.";

    if (error.status === 400) {
      message = 'Position FEN invalide ou illégale.';
    } else if (error.status === 429) {
      message = "Trop de requêtes vers les API externes (Lichess / YouTube). Réessayez dans un instant.";
    } else if (error.error?.detail) {
      message = error.error.detail;
    }

    return throwError(() => new Error(message));
  }
}