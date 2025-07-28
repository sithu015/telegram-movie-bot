const bcrypt = require('bcrypt');
const Database = require('./database');

async function initializeDatabase() {
  const db = new Database();
  
  try {
    // Ensure tables are created
    db.init();
    
    // Wait a bit for the tables to be created
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    // Check if admin user already exists
    const adminUser = await db.getUserByUsername('admin');
    
    if (!adminUser) {
      // Create default admin user
      const saltRounds = 10;
      const passwordHash = await bcrypt.hash('admin', saltRounds);
      
      const user = await db.addUser('admin', passwordHash, true);
      console.log('Admin user created successfully:');
      console.log('- Username: admin');
      console.log('- Password: admin (please change in production!)');
    } else {
      console.log('Admin user already exists');
    }
    
    console.log('Database initialization completed');
  } catch (error) {
    console.error('Database initialization error:', error);
  } finally {
    db.close();
  }
}

// Run the initialization
initializeDatabase();