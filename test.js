// Simple test to verify basic functionality
const fs = require('fs');
const path = require('path');

console.log('Testing basic functionality...');

// Test directory creation
try {
  const testDir = path.join(__dirname, 'test-downloads');
  if (!fs.existsSync(testDir)) {
    fs.mkdirSync(testDir);
    console.log('✓ Downloads directory created successfully');
  }
  
  // Clean up
  if (fs.existsSync(testDir)) {
    fs.rmdirSync(testDir);
  }
  console.log('✓ Cleanup completed');
} catch (error) {
  console.error('✗ Error with directory operations:', error);
}

// Test file creation
try {
  const testFile = path.join(__dirname, 'test.txt');
  fs.writeFileSync(testFile, 'test content');
  console.log('✓ File creation test passed');
  
  // Clean up
  if (fs.existsSync(testFile)) {
    fs.unlinkSync(testFile);
  }
  console.log('✓ File cleanup completed');
} catch (error) {
  console.error('✗ Error with file operations:', error);
}

console.log('Basic tests completed!');