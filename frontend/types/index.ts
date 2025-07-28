export interface Movie {
  id: number;
  title: string;
  title_my?: string;
  description?: string;
  description_my?: string;
  poster_path?: string;
  backdrop_path?: string;
  vote_average?: number;
  vote_count?: number;
  release_date?: string;
  created_at?: string;
  updated_at?: string;
  telegram_file_id?: string;
  original_url?: string;
  file_size?: number;
  uploader_id?: number;
  quality?: string;
  runtime?: number;
  genres?: string[];
  status?: string;
}

export interface User {
  id: number;
  telegram_id?: string;
  username?: string;
  email?: string;
  is_active: boolean;
  is_admin: boolean;
  created_at?: string;
  last_login?: string;
}

export interface SearchResult {
  query: string;
  results: Movie[];
  total: number;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
  error?: string;
}

export interface LoginForm {
  email: string;
  password: string;
}

export interface RegisterForm {
  email: string;
  password: string;
  username: string;
  telegram_id?: string;
} 