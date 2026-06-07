import sharp from 'sharp';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Sidebar background color (from Sidebar.css: #1e293b)
const SIDEBAR_COLOR = { r: 30, g: 41, b: 59, alpha: 1 };

async function processImage() {
  try {
    const imagePath = path.join(__dirname, 'armukt.jpeg');
    
    // Read image, flatten with sidebar color background
    await sharp(imagePath)
      .flatten({ background: SIDEBAR_COLOR })
      .toFile(`${imagePath}.processed`);
    
    // Replace original with processed image
    const fs = await import('fs');
    const path_module = await import('path');
    fs.renameSync(`${imagePath}.processed`, imagePath);
    
    console.log(`✓ Image reprocessed with background color: RGB(${SIDEBAR_COLOR.r}, ${SIDEBAR_COLOR.g}, ${SIDEBAR_COLOR.b}) = #1E293B`);
  } catch (error) {
    console.error('Error processing image:', error.message);
    process.exit(1);
  }
}

processImage();
