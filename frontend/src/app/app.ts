import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { Chess, Square } from 'chess.js';
import { ChessAgentService } from './services/chess-agent.service';
import { AgentAnalysisResponse } from './models/chess.models';

interface DemoPosition {
  label: string;
  fen: string;
}

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App implements OnInit {
  private readonly chessAgent = inject(ChessAgentService);
  private readonly sanitizer = inject(DomSanitizer);

  readonly initialFen = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

  private game = new Chess(this.initialFen);

  currentFen = signal<string>(this.initialFen);
  selectedDemoFen = signal<string>(this.initialFen);
  isFlipped = signal<boolean>(false);
  selectedSquare = signal<Square | null>(null);
  legalTargets = signal<Square[]>([]);

  analysis = signal<AgentAnalysisResponse | null>(null);
  isLoading = signal<boolean>(false);
  errorMessage = signal<string | null>(null);

  private readonly pieceSymbols: Record<string, string> = {
    wp: '♙', wn: '♘', wb: '♗', wr: '♖', wq: '♕', wk: '♔',
    bp: '♟', bn: '♞', bb: '♝', br: '♜', bq: '♛', bk: '♚'
  };

  readonly demoPositions: DemoPosition[] = [
    {
      label: '1. Position de départ',
      fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
    },
    {
      label: '2. Défense Sicilienne (1. e4 c5)',
      fen: 'rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2'
    },
    {
      label: '3. Partie Espagnole / Ruy Lopez',
      fen: 'r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3'
    },
    {
      label: '4. Gambit Dame Refusé',
      fen: 'rnbqkbnr/ppp2ppp/4p3/3p4/2PP4/8/PP2PPPP/RNBQKBNR w KQkq - 0 3'
    },
    {
      label: '5. Mat du Berger en 1 coup (Qxf7#)',
      fen: 'r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4'
    },
    {
      label: '6. Coup hors théorie (Stockfish)',
      fen: 'rnbqkbnr/ppppppp1/8/7p/P7/R7/1PPPPPPP/1NBQKBNR b Kkq - 1 2'
    },
    {
      label: '7. Finale Roi + Pion (Opposition)',
      fen: '8/8/4k3/8/4P3/4K3/8/8 w - - 0 1'
    }
  ];

  boardRows = computed(() => {
    const fen = this.currentFen();
    const flipped = this.isFlipped();
    const board = new Chess(fen).board();

    const rows = board.map((row, rIdx) =>
      row.map((cell, cIdx) => {
        const file = String.fromCharCode(97 + cIdx);
        const rank = String(8 - rIdx);
        const square = `${file}${rank}` as Square;
        const symbol = cell ? this.pieceSymbols[`${cell.color}${cell.type}`] : '';
        return {
          square,
          file,
          rank,
          symbol,
          color: cell?.color ?? null,
          isDark: (rIdx + cIdx) % 2 === 1
        };
      })
    );

    const orientedRows = flipped
      ? rows.slice().reverse().map((row) => row.slice().reverse())
      : rows;

    return orientedRows.map((row, visualRowIdx) =>
      row.map((cell, visualColIdx) => ({
        ...cell,
        rankLabel: visualColIdx === 0 ? cell.rank : null,
        fileLabel: visualRowIdx === 7 ? cell.file : null
      }))
    );
  });

  ngOnInit(): void {
    this.analyzePosition(this.initialFen);
  }

  onSelectDemo(event: Event): void {
    const fen = (event.target as HTMLSelectElement).value;
    if (!fen) return;

    this.selectedDemoFen.set(fen);
    this.loadPositionOnBoard(fen);
  }

  resetBoard(): void {
    this.selectedDemoFen.set(this.initialFen);
    this.loadPositionOnBoard(this.initialFen);
  }

  reverseBoard(): void {
    this.isFlipped.update((v) => !v);
  }

  onSquareClick(square: Square): void {
    const selected = this.selectedSquare();

    if (selected && this.legalTargets().includes(square)) {
      const move = this.game.move({ from: selected, to: square, promotion: 'q' });
      if (move) {
        const newFen = this.game.fen();
        this.currentFen.set(newFen);
        this.selectedDemoFen.set('');
        this.selectedSquare.set(null);
        this.legalTargets.set([]);
        this.analyzePosition(newFen);
        return;
      }
    }

    const piece = this.game.get(square);
    if (piece && piece.color === this.game.turn()) {
      this.selectedSquare.set(square);
      const moves = this.game.moves({ square, verbose: true });
      this.legalTargets.set(moves.map((m) => m.to));
    } else {
      this.selectedSquare.set(null);
      this.legalTargets.set([]);
    }
  }

  private loadPositionOnBoard(fen: string): void {
    try {
      this.game = new Chess(fen);
      const normalizedFen = this.game.fen();
      this.selectedSquare.set(null);
      this.legalTargets.set([]);
      this.currentFen.set(normalizedFen);
      this.analyzePosition(normalizedFen);
    } catch (e) {
      console.error('FEN invalide :', fen, e);
      this.errorMessage.set('Position FEN invalide.');
    }
  }

  analyzePosition(fen: string): void {
    this.isLoading.set(true);
    this.errorMessage.set(null);

    this.chessAgent.analyzePosition(fen).subscribe({
      next: (res) => {
        this.analysis.set(res);
        this.isLoading.set(false);
      },
      error: (err) => {
        console.error('Erreur analyse agent :', err);
        this.errorMessage.set('Impossible de contacter l’agent d’analyse.');
        this.isLoading.set(false);
      }
    });
  }

  getSafeVideoUrl(url: string): SafeResourceUrl {
    return this.sanitizer.bypassSecurityTrustResourceUrl(url);
  }

  getWinPercent(wins: number, total: number): number {
    return total > 0 ? Math.round((wins / total) * 100) : 0;
  }
}
