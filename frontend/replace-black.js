import sharp from 'sharp';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Sidebar background color
const SIDEBAR_COLOR = { r: 30, g: 41, b: 59 };

async function replaceBlackBackground() {
  try {
    const imagePath = path.join(__dirname, 'armukt.jpeg');
    
    // Read and process image
    const image = await sharp(imagePath)
      .toColorspace('srgb')
      .raw()
      .toBuffer({ resolveWithObject: true });
    
    const { data, info } = image;
    const { width, height, channels } = info;
    
    // Replace black/very dark pixels with sidebar color
    const tolerance = 50;
    
    for (let i = 0; i < data.length; i += channels) {
      const r = data[i];
      const g = data[i + 1];
      const b = data[i + 2];
      
      // If pixel is very dark (black background)
      if (r < tolerance && g < tolerance && b < tolerance) {
        data[i] = SIDEBAR_COLOR.r;
        data[i + 1] = SIDEBAR_COLOR.g;
        data[i + 2] = SIDEBAR_COLOR.b;
      }
    }
    
    // Write back to file
    await sharp(data, {
      raw: { width, height, channels: channels }
    })
    .toFile(imagePath);
    
    console.log(`✓ Black background replaced with sidebar color RGB(${SIDEBAR_COLOR.r}, ${SIDEBAR_COLOR.g}, ${SIDEBAR_COLOR.b}) = #1E293B`);
  } catch (error) {
    console.error('Error processing image:', error.message);
    process.exit(1);
  }
}

replaceBlackBackground();
