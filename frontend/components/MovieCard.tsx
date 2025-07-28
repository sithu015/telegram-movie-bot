import Image from 'next/image';
import { Star, Calendar, FileText } from 'lucide-react';
import { Movie } from '@/types';

interface MovieCardProps {
  movie: Movie;
  onClick?: () => void;
}

export default function MovieCard({ movie, onClick }: MovieCardProps) {
  const formatDate = (dateString?: string) => {
    if (!dateString) return 'Unknown';
    return new Date(dateString).getFullYear();
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return '';
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
  };

  return (
    <div 
      className="bg-white rounded-lg shadow-md overflow-hidden hover:shadow-xl transition-shadow cursor-pointer"
      onClick={onClick}
    >
      <div className="relative h-96">
        {movie.poster_path ? (
          <Image
            src={`https://image.tmdb.org/t/p/w500${movie.poster_path}`}
            alt={movie.title}
            fill
            className="object-cover"
          />
        ) : (
          <div className="w-full h-full bg-gray-200 flex items-center justify-center">
            <FileText className="w-16 h-16 text-gray-400" />
          </div>
        )}
        {movie.vote_average && (
          <div className="absolute top-2 right-2 bg-black bg-opacity-75 text-white px-2 py-1 rounded flex items-center">
            <Star className="w-4 h-4 text-yellow-400 mr-1" />
            <span className="text-sm font-semibold">{movie.vote_average.toFixed(1)}</span>
          </div>
        )}
      </div>
      
      <div className="p-4">
        <h3 className="font-bold text-lg mb-1 text-gray-900">{movie.title}</h3>
        {movie.title_my && (
          <p className="text-gray-600 text-sm mb-2">{movie.title_my}</p>
        )}
        
        <div className="flex justify-between items-center mb-2">
          <div className="flex items-center text-gray-500 text-sm">
            <Calendar className="w-4 h-4 mr-1" />
            <span>{formatDate(movie.release_date)}</span>
          </div>
          {movie.file_size && (
            <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">
              {formatFileSize(movie.file_size)}
            </span>
          )}
        </div>
        
        {movie.description && (
          <p className="text-gray-600 text-sm line-clamp-2">
            {movie.description}
          </p>
        )}
        
        {movie.description_my && (
          <p className="text-gray-500 text-xs mt-1 line-clamp-2">
            {movie.description_my}
          </p>
        )}
      </div>
    </div>
  );
} 