'use client';

import { useState } from 'react';
import { Movie } from '@/types';
import { Star, Heart, Play, Download, Share2, MoreVertical } from 'lucide-react';
import { motion } from 'framer-motion';

interface AdvancedMovieCardProps {
  movie: Movie;
  onRating?: (rating: number) => void;
  onWatchlist?: () => void;
  onDownload?: () => void;
  onShare?: () => void;
  isInWatchlist?: boolean;
  userRating?: number;
  showActions?: boolean;
}

export default function AdvancedMovieCard({
  movie,
  onRating,
  onWatchlist,
  onDownload,
  onShare,
  isInWatchlist = false,
  userRating = 0,
  showActions = true
}: AdvancedMovieCardProps) {
  const [isHovered, setIsHovered] = useState(false);
  const [showRating, setShowRating] = useState(false);
  const [tempRating, setTempRating] = useState(userRating);

  const handleRating = (rating: number) => {
    setTempRating(rating);
    onRating?.(rating);
    setShowRating(false);
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return '';
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
  };

  const getQualityBadge = (quality?: string) => {
    if (!quality) return null;
    
    const qualityColors = {
      '720p': 'bg-green-500',
      '1080p': 'bg-blue-500',
      '4K': 'bg-purple-500',
      'HD': 'bg-yellow-500'
    };

    return (
      <span className={`px-2 py-1 text-xs font-semibold text-white rounded ${qualityColors[quality as keyof typeof qualityColors] || 'bg-gray-500'}`}>
        {quality}
      </span>
    );
  };

  return (
    <motion.div
      className="relative group bg-white rounded-xl shadow-lg overflow-hidden hover:shadow-2xl transition-all duration-300"
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      whileHover={{ y: -5 }}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* Poster Image */}
      <div className="relative aspect-[2/3] overflow-hidden">
        <img
          src={movie.poster_path || '/placeholder-movie.jpg'}
          alt={movie.title}
          className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-110"
        />
        
        {/* Overlay on hover */}
        <div className={`absolute inset-0 bg-black bg-opacity-50 transition-opacity duration-300 ${
          isHovered ? 'opacity-100' : 'opacity-0'
        }`}>
          <div className="flex items-center justify-center h-full">
            <div className="flex space-x-2">
              <button
                onClick={onDownload}
                className="p-2 bg-blue-600 text-white rounded-full hover:bg-blue-700 transition-colors"
                title="Download"
              >
                <Download size={20} />
              </button>
              <button
                onClick={onShare}
                className="p-2 bg-gray-600 text-white rounded-full hover:bg-gray-700 transition-colors"
                title="Share"
              >
                <Share2 size={20} />
              </button>
            </div>
          </div>
        </div>

        {/* Quality Badge */}
        {getQualityBadge(movie.quality)}

        {/* Rating Stars */}
        <div className="absolute top-2 right-2 bg-black bg-opacity-75 rounded-lg p-1">
          <div className="flex items-center space-x-1">
            <Star size={12} className="text-yellow-400 fill-current" />
            <span className="text-white text-xs font-semibold">
              {movie.vote_average?.toFixed(1) || 'N/A'}
            </span>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="p-4">
        {/* Title */}
        <div className="mb-2">
          <h3 className="font-semibold text-gray-900 text-sm line-clamp-2 mb-1">
            {movie.title}
          </h3>
          {movie.title_my && (
            <p className="text-gray-600 text-xs line-clamp-1">
              {movie.title_my}
            </p>
          )}
        </div>

        {/* Meta Information */}
        <div className="flex items-center justify-between text-xs text-gray-500 mb-3">
          <span>{movie.release_date?.split('-')[0] || 'N/A'}</span>
          {movie.runtime && (
            <span>{Math.floor(movie.runtime / 60)}h {movie.runtime % 60}m</span>
          )}
          {movie.file_size && (
            <span>{formatFileSize(movie.file_size)}</span>
          )}
        </div>

        {/* Genres */}
        {movie.genres && movie.genres.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-3">
            {movie.genres.slice(0, 2).map((genre, index) => (
              <span
                key={index}
                className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full"
              >
                {genre}
              </span>
            ))}
          </div>
        )}

        {/* Actions */}
        {showActions && (
          <div className="flex items-center justify-between">
            {/* Rating */}
            <div className="relative">
              <button
                onClick={() => setShowRating(!showRating)}
                className="flex items-center space-x-1 text-gray-600 hover:text-yellow-500 transition-colors"
              >
                <Star size={16} className={userRating > 0 ? 'text-yellow-400 fill-current' : ''} />
                <span className="text-xs">
                  {userRating > 0 ? userRating : 'Rate'}
                </span>
              </button>

              {/* Rating Popup */}
              {showRating && (
                <div className="absolute bottom-full left-0 mb-2 bg-white border border-gray-200 rounded-lg shadow-lg p-2 z-10">
                  <div className="flex space-x-1">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        onClick={() => handleRating(star)}
                        className={`p-1 hover:scale-110 transition-transform ${
                          star <= tempRating ? 'text-yellow-400' : 'text-gray-300'
                        }`}
                      >
                        <Star size={16} className={star <= tempRating ? 'fill-current' : ''} />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Watchlist */}
            <button
              onClick={onWatchlist}
              className={`p-2 rounded-full transition-colors ${
                isInWatchlist
                  ? 'bg-red-500 text-white hover:bg-red-600'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
              title={isInWatchlist ? 'Remove from watchlist' : 'Add to watchlist'}
            >
              <Heart size={16} className={isInWatchlist ? 'fill-current' : ''} />
            </button>

            {/* Play Button */}
            <button
              onClick={onDownload}
              className="flex items-center space-x-1 bg-blue-600 text-white px-3 py-1 rounded-lg hover:bg-blue-700 transition-colors"
            >
              <Play size={14} />
              <span className="text-xs">Watch</span>
            </button>
          </div>
        )}
      </div>

      {/* Status Badge */}
      {movie.status && movie.status !== 'available' && (
        <div className="absolute top-2 left-2">
          <span className={`px-2 py-1 text-xs font-semibold text-white rounded ${
            movie.status === 'processing' ? 'bg-yellow-500' :
            movie.status === 'error' ? 'bg-red-500' : 'bg-gray-500'
          }`}>
            {movie.status}
          </span>
        </div>
      )}
    </motion.div>
  );
} 