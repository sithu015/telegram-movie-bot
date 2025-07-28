const sqlite3 = require('sqlite3').verbose();
const path = require('path');

class Database {
  constructor() {
    // Create or connect to the database
    this.db = new sqlite3.Database(path.join(__dirname, 'movies.db'));
  }
  
  init() {
    // Create movies table
    this.db.serialize(() => {
      this.db.run(`
        CREATE TABLE IF NOT EXISTS movies (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          title TEXT NOT NULL,
          director TEXT,
          actors TEXT,
          year TEXT,
          size TEXT,
          provider TEXT,
          seeds INTEGER,
          file_name TEXT,
          uploaded BOOLEAN DEFAULT FALSE,
          created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
      `);
      
      // Create users table
      this.db.run(`
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          username TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL,
          is_admin BOOLEAN DEFAULT FALSE,
          created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
      `);
      
      // Create sessions table
      this.db.run(`
        CREATE TABLE IF NOT EXISTS sessions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER,
          token TEXT UNIQUE NOT NULL,
          expires_at DATETIME,
          FOREIGN KEY (user_id) REFERENCES users (id)
        )
      `);
    });
  }
  
  // Movie methods
  addMovie(movie) {
    return new Promise((resolve, reject) => {
      const stmt = this.db.prepare(`
        INSERT INTO movies (title, director, actors, year, size, provider, seeds, file_name, uploaded)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
      `);
      
      const actors = Array.isArray(movie.actors) ? JSON.stringify(movie.actors) : movie.actors;
      
      stmt.run([
        movie.title,
        movie.director,
        actors,
        movie.year,
        movie.size,
        movie.provider,
        movie.seeds,
        movie.fileName,
        movie.uploaded ? 1 : 0
      ], function(err) {
        if (err) {
          reject(err);
        } else {
          resolve({ id: this.lastID, ...movie });
        }
      });
      
      stmt.finalize();
    });
  }
  
  getAllMovies() {
    return new Promise((resolve, reject) => {
      this.db.all('SELECT * FROM movies ORDER BY created_at DESC', (err, rows) => {
        if (err) {
          reject(err);
        } else {
          // Parse actors JSON
          const movies = rows.map(movie => ({
            ...movie,
            actors: movie.actors ? JSON.parse(movie.actors) : [],
            uploaded: movie.uploaded === 1
          }));
          resolve(movies);
        }
      });
    });
  }
  
  searchMovies(query) {
    return new Promise((resolve, reject) => {
      const sql = `
        SELECT * FROM movies 
        WHERE LOWER(title) LIKE LOWER(?) 
        OR LOWER(director) LIKE LOWER(?) 
        OR actors LIKE ?
        ORDER BY created_at DESC
      `;
      
      const searchTerm = `%${query}%`;
      const actorsTerm = `%${query}%`;
      
      this.db.all(sql, [searchTerm, searchTerm, actorsTerm], (err, rows) => {
        if (err) {
          reject(err);
        } else {
          // Parse actors JSON
          const movies = rows.map(movie => ({
            ...movie,
            actors: movie.actors ? JSON.parse(movie.actors) : [],
            uploaded: movie.uploaded === 1
          }));
          resolve(movies);
        }
      });
    });
  }
  
  updateMovieUploaded(id, uploaded) {
    return new Promise((resolve, reject) => {
      this.db.run(
        'UPDATE movies SET uploaded = ? WHERE id = ?',
        [uploaded ? 1 : 0, id],
        function(err) {
          if (err) {
            reject(err);
          } else {
            resolve(this.changes > 0);
          }
        }
      );
    });
  }
  
  // User methods
  addUser(username, passwordHash, isAdmin = false) {
    return new Promise((resolve, reject) => {
      const stmt = this.db.prepare(`
        INSERT INTO users (username, password_hash, is_admin)
        VALUES (?, ?, ?)
      `);
      
      stmt.run([username, passwordHash, isAdmin ? 1 : 0], function(err) {
        if (err) {
          reject(err);
        } else {
          resolve({ id: this.lastID, username, isAdmin });
        }
      });
      
      stmt.finalize();
    });
  }
  
  getUserByUsername(username) {
    return new Promise((resolve, reject) => {
      this.db.get(
        'SELECT * FROM users WHERE username = ?',
        [username],
        (err, row) => {
          if (err) {
            reject(err);
          } else {
            if (row) {
              resolve({
                ...row,
                isAdmin: row.is_admin === 1
              });
            } else {
              resolve(null);
            }
          }
        }
      );
    });
  }
  
  getUserById(id) {
    return new Promise((resolve, reject) => {
      this.db.get(
        'SELECT * FROM users WHERE id = ?',
        [id],
        (err, row) => {
          if (err) {
            reject(err);
          } else {
            if (row) {
              resolve({
                ...row,
                isAdmin: row.is_admin === 1
              });
            } else {
              resolve(null);
            }
          }
        }
      );
    });
  }
  
  // Session methods
  createSession(userId, token, expiresAt) {
    return new Promise((resolve, reject) => {
      const stmt = this.db.prepare(`
        INSERT INTO sessions (user_id, token, expires_at)
        VALUES (?, ?, ?)
      `);
      
      stmt.run([userId, token, expiresAt], function(err) {
        if (err) {
          reject(err);
        } else {
          resolve({ id: this.lastID, userId, token, expiresAt });
        }
      });
      
      stmt.finalize();
    });
  }
  
  getSessionByToken(token) {
    return new Promise((resolve, reject) => {
      this.db.get(`
        SELECT s.*, u.username, u.is_admin 
        FROM sessions s 
        JOIN users u ON s.user_id = u.id 
        WHERE s.token = ? AND s.expires_at > datetime('now')
      `, [token], (err, row) => {
        if (err) {
          reject(err);
        } else {
          if (row) {
            resolve({
              ...row,
              isAdmin: row.is_admin === 1
            });
          } else {
            resolve(null);
          }
        }
      });
    });
  }
  
  deleteSession(token) {
    return new Promise((resolve, reject) => {
      this.db.run('DELETE FROM sessions WHERE token = ?', [token], function(err) {
        if (err) {
          reject(err);
        } else {
          resolve(this.changes > 0);
        }
      });
    });
  }
  
  close() {
    this.db.close();
  }
}

module.exports = Database;