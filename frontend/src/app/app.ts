import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { Chess, Square } from 'chess.js';
import { ChessAgentService } from './services/chess-agent.service';
import { AgentAnalysisResponse } from './models/chess.models';

export interface DemoPosition {
  label: string;
  fen: string;
}

export interface BoardSquare {
  square: Square;
  piece: string | null;
  isDark: boolean;
}

const PIECE_GLYPHS: Record<string, string> = {
  wP: '♙',
  wN: '♘',
  wB: '♗',
  wR: '♖',
  wQ: '♕',
  wK: '♔',
  bP: '♟',
  bN: '♞',
  bB: '♝',
  bR: '♜',
  bQ: '♛',
  bK: '♚',
};

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  private readonly agentService = inject(ChessAgentService);
  private readonly sanitizer = inject(DomSanitizer);
  private readonly chess = new Chess();

  readonly demoPositions: DemoPosition[] = [
    {
      label: '1. Position de départ (Théorie Lichess)',
      fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
    },
    {
      label: '2. Défense Sicilienne (1. e4 c5)',
      fen: 'rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2',
    },
    {
      label: '3. Partie Espagnole - Ruy Lopez (3... a6)',
      fen: 'r1bqkbnr/1ppp1ppp/p1n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4',
    },
    {
      label: '4. Gambit Dame Refusé (2... e6)',
      fen: 'rnbqkbnr/ppp2ppp/4p3/3p4/2PP4/8/PP2PPPP/RNBQKBNR w KQkq - 0 3',
    },
    {
      label: '5. Mat du Berger en 1 coup (Qxf7#)',
      fen: 'r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4',
    },
    {
      label: '6. Position hors théorie (Stockfish)',
      fen: 'rn1qkbnr/pppb1pp1/4p2p/3pP3/8/5Q2/PPPPKPPP/RNB2BNR w kq - 0 5',
    },
    {
      label: '7. Finale Roi + Pion gagnante (Stockfish)',
      fen: '4k3/8/8/8/8/8/4P3/4K3 w - - 0 1',
    },
  ];

  currentFen = signal<string>(this.demoPositions[0].fen);
  selectedDemoFen = signal<string>(this.demoPositions[0].fen);
  selectedSquare = signal<Square | null>(null);
  legalTargets = signal<Square[]>([]);
  lastMove = signal<{ from: Square; to: Square } | null>(null);
  flipped = signal<boolean>(false);
  boardTick = signal<number>(0);

  analysis = signal<AgentAnalysisResponse | null>(null);
  isLoading = signal<boolean>(false);
  errorMessage = signal<string | null>(null);

  displayedRanks = computed<string[]>(() =>
    this.flipped()
      ? ['1', '2', '3', '4', '5', '6', '7', '8']
      : ['8', '7', '6', '5', '4', '3', '2', '1']
  );

  displayedFiles = computed<string[]>(() =>
    this.flipped()
      ? ['h', 'g', 'f', 'e', 'd', 'c', 'b', 'a']
      : ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
  );

  squares = computed<BoardSquare[]>(() => {
    this.boardTick();
    const files = this.displayedFiles();
    const ranks = this.displayedRanks();
    const result: BoardSquare[] = [];

    ranks.forEach((rank) => {
      files.forEach((file) => {
        const sq = `${file}${rank}` as Square;
        const p = this.chess.get(sq);
        const fileIndex = 'abcdefgh'.indexOf(file);
        const rankIndex = Number(rank) - 1;
        result.push({
          square: sq,
          piece: p ? PIECE_GLYPHS[`${p.color}${p.type.toUpperCase()}`] : null,
          isDark: (fileIndex + rankIndex) % 2 === 0,
        });
      });
    });

    return result;
  });

  ngOnInit(): void {
    this.loadPositionOnBoard(this.demoPositions[0].fen);
  }

  onSelectDemo(event: Event): void {
    const fen = (event.target as HTMLSelectElement).value;
    if (!fen) return;
    this.selectedDemoFen.set(fen);
    this.loadPositionOnBoard(fen);
  }

  resetBoard(): void {
    const startFen = this.demoPositions[0].fen;
    this.selectedDemoFen.set(startFen);
    this.loadPositionOnBoard(startFen);
  }

  flipBoard(): void {
    this.flipped.update((v) => !v);
  }

  onSquareClick(sq: Square): void {
    const currentSelected = this.selectedSquare();

    if (currentSelected && this.legalTargets().includes(sq)) {
      const move = this.chess.move({ from: currentSelected, to: sq, promotion: 'q' });
      if (move) {
        this.lastMove.set({ from: move.from, to: move.to });
        this.selectedSquare.set(null);
        this.legalTargets.set([]);
        this.boardTick.update((n) => n + 1);
        const newFen = this.chess.fen();
        this.currentFen.set(newFen);
        this.selectedDemoFen.set('');
        this.analyzePosition(newFen);
        return;
      }
    }

    const piece = this.chess.get(sq);
    if (piece && piece.color === this.chess.turn()) {
      this.selectedSquare.set(sq);
      const moves = this.chess.moves({ square: sq, verbose: true });
      this.legalTargets.set(moves.map((m) => m.to));
    } else {
      this.selectedSquare.set(null);
      this.legalTargets.set([]);
    }
  }

  getSafeVideoUrl(url: string): SafeResourceUrl {
    return this.sanitizer.bypassSecurityTrustResourceUrl(url);
  }

  getWinPercent(wins: number, total: number): number {
    return total > 0 ? Math.round((wins / total) * 100) : 0;
  }

  private loadPositionOnBoard(fen: string): void {
    this.chess.load(fen);
    this.selectedSquare.set(null);
    this.legalTargets.set([]);
    this.lastMove.set(null);
    this.boardTick.update((n) => n + 1);
    this.currentFen.set(fen);
    this.analyzePosition(fen);
  }

  private analyzePosition(fen: string): void {
    this.isLoading.set(true);
    this.errorMessage.set(null);
    this.agentService.analyzePosition(fen).subscribe({
      next: (res) => {
        this.analysis.set(res);
        this.isLoading.set(false);
      },
      error: (err) => {
        this.errorMessage.set(err?.error?.detail || 'Erreur de communication avec le backend.');
        this.isLoading.set(false);
      },
    });
  }
}