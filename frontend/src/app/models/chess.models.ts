export interface TheoreticalMove {
  uci: string;
  san: string;
  white_wins: number;
  draws: number;
  black_wins: number;
  total_games: number;
}

export interface MovesResponse {
  fen: string;
  is_theoretical: boolean;
  opening_name: string | null;
  moves: TheoreticalMove[];
}

export interface EvaluationResponse {
  fen: string;
  evaluation_type: 'cp' | 'mate';
  value: number;
  best_move: string | null;
}

export interface RagResult {
  score: number;
  title: string;
  eco: string;
  moves: string;
  text: string;
}

export interface VideoItem {
  video_id: string;
  title: string;
  channel_title: string;
  published_at: string;
  thumbnail_url: string;
  watch_url: string;
  embed_url: string;
}

export interface AgentAnalysisResponse {
  fen: string;
  source: 'lichess' | 'stockfish';
  lichess_result: MovesResponse | null;
  stockfish_result: EvaluationResponse | null;
  rag_results: RagResult[] | null;
  videos: VideoItem[] | null;
  coach_explanation?: string;
}