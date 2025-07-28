'use client';

import { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { moviesAPI } from '@/lib/api';
import MovieCard from '@/components/MovieCard';
import SearchBar from '@/components/SearchBar';
import { Movie } from '@/types';
import { Loader2, Film } from 'lucide-react';

export default function HomePage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [movies, setMovies] = useState<Movie[]>([]);

  // Fetch all movies
  const { data: allMovies, isLoading: isLoadingMovies, error } = useQuery({
    queryKey: ['movies'],
    queryFn: () => moviesAPI.getAll(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  // Search movies
  const { data: searchResults, isLoading: isSearching } = useQuery({
    queryKey: ['search', searchQuery],
    queryFn: () => moviesAPI.search(searchQuery),
    enabled: searchQuery.length > 0,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });

  useEffect(() => {
    if (searchQuery && searchResults) {
      setMovies(searchResults.results);
    } else if (allMovies) {
      setMovies(allMovies.movies);
    }
  }, [searchQuery, searchResults, allMovies]);

  const handleSearch = (query: string) => {
    setSearchQuery(query);
  };

  if (error) {
    return (
      <div className="text-center py-12">
        <div className="text-red-600 text-lg mb-4">အမှားတစ်ခု ဖြစ်ပွားခဲ့သည်</div>
        <p className="text-gray-600">ကျေးဇူးပြု၍ နောက်တစ်ကြိမ် ထပ်မံကြိုးစားကြည့်ပါ။</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          Movie Bot မှ ကြိုဆိုပါတယ်
        </h1>
        <p className="text-lg text-gray-600 mb-8">
          သင့်ရဲ့ ရုပ်ရှင်များကို ရှာဖွေပြီး ကြည့်ရှုနိုင်ပါသည်
        </p>
      </div>

      {/* Search Bar */}
      <div className="max-w-2xl mx-auto">
        <SearchBar onSearch={handleSearch} />
      </div>

      {/* Loading State */}
      {(isLoadingMovies || isSearching) && (
        <div className="flex justify-center items-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          <span className="ml-2 text-gray-600">
            {isSearching ? 'ရှာဖွေနေသည်...' : 'ရုပ်ရှင်များ ဖွင့်နေသည်...'}
          </span>
        </div>
      )}

      {/* Results */}
      {!isLoadingMovies && !isSearching && (
        <div>
          {searchQuery && (
            <div className="mb-6">
              <h2 className="text-2xl font-semibold text-gray-900 mb-2">
                ရှာဖွေမှုရလဒ်များ
              </h2>
              <p className="text-gray-600">
                "{searchQuery}" အတွက် {movies.length} ခု တွေ့ရှိခဲ့သည်
              </p>
            </div>
          )}

          {movies.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {movies.map((movie) => (
                <MovieCard
                  key={movie.id}
                  movie={movie}
                  onClick={() => {
                    // Handle movie click - could navigate to detail page
                    console.log('Movie clicked:', movie.title);
                  }}
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <Film className="w-16 h-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-xl font-semibold text-gray-900 mb-2">
                ရုပ်ရှင်များ မတွေ့ရပါ
              </h3>
              <p className="text-gray-600">
                {searchQuery 
                  ? 'သင့်ရဲ့ ရှာဖွေမှုနဲ့ ကိုက်ညီသော ရုပ်ရှင်များ မရှိပါ။'
                  : 'ရုပ်ရှင်များ မရှိသေးပါ။'
                }
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
