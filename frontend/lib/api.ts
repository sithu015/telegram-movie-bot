import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Token interceptor
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// API functions
export const authAPI = {
  login: async (email: string, password: string) => {
    const response = await api.post('/api/auth/login', {
      username: email,
      password,
    });
    return response.data;
  },
  
  register: async (userData: any) => {
    const response = await api.post('/api/auth/register', userData);
    return response.data;
  },
};

export const moviesAPI = {
  search: async (query: string) => {
    const response = await api.get(`/api/search?q=${encodeURIComponent(query)}`);
    return response.data;
  },
  
  getAll: async (params?: { skip?: number; limit?: number; search?: string }) => {
    const response = await api.get('/api/movies', { params });
    return response.data;
  },
  
  getById: async (id: number) => {
    const response = await api.get(`/api/movies/${id}`);
    return response.data;
  },
  
  getPopular: async () => {
    const response = await api.get('/api/movies/popular');
    return response.data;
  },
};

export const tmdbAPI = {
  search: async (query: string, page: number = 1) => {
    const response = await api.get(`/api/tmdb/search?q=${encodeURIComponent(query)}&page=${page}`);
    return response.data;
  },
  
  getPopular: async (page: number = 1) => {
    const response = await api.get(`/api/tmdb/popular?page=${page}`);
    return response.data;
  },
  
  getMovieDetails: async (movieId: number) => {
    const response = await api.get(`/api/tmdb/movie/${movieId}`);
    return response.data;
  },
};

export const healthAPI = {
  check: async () => {
    const response = await api.get('/api/health');
    return response.data;
  },
}; 