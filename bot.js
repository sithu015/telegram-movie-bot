require('dotenv').config();
const { Telegraf } = require('telegraf');
let WebTorrent;
const TorrentSearchApi = require('torrent-search-api');
const axios = require('axios');
const fs = require('fs');
const path = require('path');
const Database = require('./database');
// const WebServer = require("./webserver");

// Initialize the bot with your token
const bot = new Telegraf(process.env.BOT_TOKEN);

// Enable sessions for storing context
const { session } = require('telegraf'); bot.use(session());

// Initialize torrent search
TorrentSearchApi.enablePublicProviders();

// Initialize database
const db = new Database();
db.init(); // Initialize database tables

// Create downloads directory if it doesn't exist
const downloadsDir = path.join(__dirname, 'downloads');
if (!fs.existsSync(downloadsDir)) {
  fs.mkdirSync(downloadsDir);
}

// Function to extract movie info (in a real app, you might use an API like OMDB)
function extractMovieInfo(title) {
  // This is a simplified implementation
  // In a real app, you would use a movie database API
  return {
    title: title,
    director: "Unknown",
    actors: ["Unknown"],
    year: "Unknown"
  };
}

// Command to start the bot
bot.start((ctx) => {
  ctx.reply('Welcome to the Movie Torrent Bot! Use /search <movie title> to find movies or /help for more commands.');
});

// Help command
bot.help((ctx) => {
  ctx.reply(`
Available commands:
/start - Start the bot
/help - Show this help message
/search <title/director/actor> - Search for movies by title, director, or actor
/upload <torrent_link> - Upload a movie from torrent to channel
/list - List all movies in the channel
/find <query> - Search for movies already in the channel
  `);
});

// Search command
bot.command('search', async (ctx) => {
  const query = ctx.message.text.split(' ').slice(1).join(' ');
  if (!query) {
    return ctx.reply('Please provide a search query. Usage: /search <movie title/director/actor>');
  }
  
  try {
    ctx.reply('Searching for torrents...');
    
    // Search for torrents
    const torrents = await TorrentSearchApi.search(query, 'Movies', 10);
    
    if (torrents.length === 0) {
      return ctx.reply('No torrents found for your search.');
    }
    
    // Create inline keyboard with search results
    const buttons = torrents.slice(0, 10).map((torrent, index) => {
      return [{
        text: `${torrent.title} (${torrent.size})`,
        callback_data: `torrent_${index}`
      }];
    });
    
    // Store torrents in context for later use
    ctx.session = { torrents };
    
    ctx.reply('Select a torrent to download:', {
      reply_markup: {
        inline_keyboard: buttons
      }
    });
  } catch (error) {
    console.error('Search error:', error);
    ctx.reply('An error occurred while searching for torrents.');
  }
});

// Handle torrent selection
bot.action(/torrent_(\d+)/, async (ctx) => {
  const index = parseInt(ctx.match[1]);
  
  if (!ctx.session || !ctx.session.torrents || !ctx.session.torrents[index]) {
    return ctx.answerCbQuery('Torrent not found. Please search again.');
  }
  
  const torrent = ctx.session.torrents[index];
  ctx.answerCbQuery(`Selected: ${torrent.title}`);
  
  // Send torrent info
  ctx.reply(`
Title: ${torrent.title}
Size: ${torrent.size}
Provider: ${torrent.provider}
Seeds: ${torrent.seeds}
Leeches: ${torrent.leechs}

Do you want to download this torrent?`, {
    reply_markup: {
      inline_keyboard: [
        [{ text: 'Yes, Download', callback_data: `download_${index}` }],
        [{ text: 'No, Cancel', callback_data: 'cancel' }]
      ]
    }
  });
});

// Handle download action
bot.action(/download_(\d+)/, async (ctx) => {
  const index = parseInt(ctx.match[1]);
  
  if (!ctx.session || !ctx.session.torrents || !ctx.session.torrents[index]) {
    return ctx.answerCbQuery('Torrent not found. Please search again.');
  }
  
  const torrentInfo = ctx.session.torrents[index];
  ctx.answerCbQuery(`Starting download of: ${torrentInfo.title}`);
  ctx.reply(`Starting download of: ${torrentInfo.title}`);
  
  try {
    // Get torrent magnet or link
    const torrent = await TorrentSearchApi.getTorrent(torrentInfo);
    
    // Start downloading with WebTorrent
    WebTorrent = (await import('webtorrent')).default; const client = new WebTorrent();
    
    ctx.reply('Download started... This may take a while.');
    
    client.add(torrent.magnet, { path: downloadsDir }, async (torrent) => {
      const fileName = torrent.files[0]?.name || 'movie';
      ctx.reply(`Download completed: ${fileName}`);
      
      // Extract movie info
      const movieInfo = extractMovieInfo(torrentInfo.title);
      
      // Store movie metadata in database
      const movie = await db.addMovie({
        title: movieInfo.title,
        director: movieInfo.director,
        actors: movieInfo.actors,
        year: movieInfo.year,
        size: torrentInfo.size,
        provider: torrentInfo.provider,
        seeds: torrentInfo.seeds,
        fileName: fileName,
        uploaded: false
      });
      
      // Offer to upload to channel
      ctx.reply(`Would you like to upload ${fileName} to the channel?`, {
        reply_markup: {
          inline_keyboard: [
            [{ text: 'Yes, Upload', callback_data: `upload_${movie.id}` }],
            [{ text: 'No, Cancel', callback_data: 'cancel' }]
          ]
        }
      });
    });
    
    client.on('error', (err) => {
      console.error('Download error:', err);
      ctx.reply('An error occurred during download.');
    });
  } catch (error) {
    console.error('Download error:', error);
    ctx.reply('An error occurred while starting the download.');
  }
});

// Handle upload action
bot.action(/upload_(\d+)/, async (ctx) => {
  const movieId = parseInt(ctx.match[1]);
  
  // Get movie from database
  const movies = await db.getAllMovies();
  const movie = movies.find(m => m.id === movieId);
  
  if (!movie) {
    return ctx.answerCbQuery('Movie not found.');
  }
  
  ctx.answerCbQuery(`Uploading: ${movie.title}`);
  ctx.reply(`Uploading: ${movie.title} to channel...`);
  
  try {
    // In a real implementation, you would upload the file to Telegram here
    // For now, we'll just mark it as uploaded in the database
    await db.updateMovieUploaded(movieId, true);
    
    // Send a message to the channel (you need to set CHANNEL_ID in environment variables)
    const channelId = process.env.CHANNEL_ID;
    if (channelId) {
      await ctx.telegram.sendMessage(channelId, `
New Movie Added:
Title: ${movie.title}
Size: ${movie.size}
Provider: ${movie.provider}
Seeds: ${movie.seeds}
      `);
      ctx.reply('Movie uploaded to channel successfully!');
    } else {
      ctx.reply('Channel ID not set. Please set CHANNEL_ID environment variable.');
    }
  } catch (error) {
    console.error('Upload error:', error);
    ctx.reply('An error occurred while uploading to the channel.');
  }
});

// Cancel action
bot.action('cancel', (ctx) => {
  ctx.answerCbQuery('Operation cancelled.');
  ctx.reply('Operation cancelled.');
});

// List command to show all movies in channel
bot.command('list', async (ctx) => {
  try {
    const movies = await db.getAllMovies();
    
    if (movies.length === 0) {
      return ctx.reply('No movies in the database yet.');
    }
    
    let message = 'Movies in database:\n\n';
    movies.forEach((movie, index) => {
      message += `${index + 1}. ${movie.title} (${movie.size}) ${movie.uploaded ? '[UPLOADED]' : '[NOT UPLOADED]'}\n`;
    });
    
    ctx.reply(message);
  } catch (error) {
    console.error('List error:', error);
    ctx.reply('An error occurred while retrieving the movie list.');
  }
});

// Find command to search movies in channel
bot.command('find', async (ctx) => {
  const query = ctx.message.text.split(' ').slice(1).join(' ').toLowerCase();
  
  if (!query) {
    return ctx.reply('Please provide a search query. Usage: /find <title/director/actor>');
  }
  
  try {
    // Search in database
    const results = await db.searchMovies(query);
    
    if (results.length === 0) {
      return ctx.reply('No movies found in the channel matching your search.');
    }
    
    let message = `Found ${results.length} movie(s):\n\n`;
    results.slice(0, 10).forEach((movie, index) => {
      message += `${index + 1}. ${movie.title} (${movie.size})\n`;
    });
    
    ctx.reply(message);
  } catch (error) {
    console.error('Find error:', error);
    ctx.reply('An error occurred while searching for movies.');
  }
});

// Upload command to upload a torrent by magnet link
bot.command('upload', async (ctx) => {
  const magnetLink = ctx.message.text.split(' ')[1];
  
  if (!magnetLink) {
    return ctx.reply('Please provide a magnet link. Usage: /upload <magnet_link>');
  }
  
  try {
    ctx.reply('Starting upload from magnet link...');
    
    // Start downloading with WebTorrent
    WebTorrent = (await import('webtorrent')).default; const client = new WebTorrent();
    
    client.add(magnetLink, { path: downloadsDir }, async (torrent) => {
      const fileName = torrent.files[0]?.name || 'movie';
      ctx.reply(`Download completed: ${fileName}`);
      
      // Extract movie info
      const movieInfo = extractMovieInfo(fileName);
      
      // Store movie metadata in database
      const movie = await db.addMovie({
        title: movieInfo.title,
        director: movieInfo.director,
        actors: movieInfo.actors,
        year: movieInfo.year,
        size: `${(torrent.length / (1024 * 1024)).toFixed(2)} MB`,
        provider: 'Magnet Link',
        seeds: 'Unknown',
        fileName: fileName,
        uploaded: false
      });
      
      // Offer to upload to channel
      ctx.reply(`Would you like to upload ${fileName} to the channel?`, {
        reply_markup: {
          inline_keyboard: [
            [{ text: 'Yes, Upload', callback_data: `upload_${movie.id}` }],
            [{ text: 'No, Cancel', callback_data: 'cancel' }]
          ]
        }
      });
    });
    
    client.on('error', (err) => {
      console.error('Download error:', err);
      ctx.reply('An error occurred during download.');
    });
  } catch (error) {
    console.error('Upload error:', error);
    ctx.reply('An error occurred while starting the upload.');
  }
});

// Launch the bot
bot.launch();
// Enable graceful stop
process.once("SIGINT", () => bot.stop("SIGINT"));
process.once("SIGTERM", () => bot.stop("SIGTERM"));
// Start the web server

