import sharp from 'sharp';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Sidebar background color (from Sidebar.css)
const SIDEBAR_COLOR = '#1e293b';
const SIDEBAR_COLOR_RGB = { r: 30, g: 41, b: 59 };

async function processImage() {
  try {
    const imagePath = path.join(__dirname, 'armukt.jpeg');
    
    // Read the image, convert black background to sidebar color
    await sharp(imagePath)
      .removeAlpha() // Remove alpha channel for JPEG
      .flatten({ background: SIDEBAR_COLOR_RGB }) // Set background color
      .toFile(`${imagePath}.tmp`);
    
    // Replace original with processed image
    const fs = await import('fs');
    fs.renameSync(`${imagePath}.tmp`, imagePath);
    
    console.log(`✓ Image background updated to ${SIDEBAR_COLOR}`);
  } catch (error) {
    console.error('Error processing image:', error.message);
    process.exit(1);
  }
}

processImage();
