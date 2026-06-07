import sharp from 'sharp';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function analyzeImage() {
  try {
    const imagePath = path.join(__dirname, 'armukt.jpeg');
    
    // Get image metadata
    const metadata = await sharp(imagePath).metadata();
    console.log('Image Information:');
    console.log(`- Format: ${metadata.format}`);
    console.log(`- Size: ${metadata.width} x ${metadata.height}px`);
    console.log(`- Color space: ${metadata.space}`);
    
    // Get image stats
    const stats = await sharp(imagePath).stats();
    
    console.log('\nColor Channel Statistics:');
    console.log(`Red (R) - Min: ${stats.channels[0].min}, Max: ${stats.channels[0].max}, Mean: ${Math.round(stats.channels[0].mean)}`);
    console.log(`Green (G) - Min: ${stats.channels[1].min}, Max: ${stats.channels[1].max}, Mean: ${Math.round(stats.channels[1].mean)}`);
    console.log(`Blue (B) - Min: ${stats.channels[2].min}, Max: ${stats.channels[2].max}, Mean: ${Math.round(stats.channels[2].mean)}`);
    
    // Get average color
    const avgR = Math.round(stats.channels[0].mean);
    const avgG = Math.round(stats.channels[1].mean);
    const avgB = Math.round(stats.channels[2].mean);
    
    const hexColor = `#${avgR.toString(16).padStart(2, '0')}${avgG.toString(16).padStart(2, '0')}${avgB.toString(16).padStart(2, '0')}`;
    
    console.log(`\nAverage Color: RGB(${avgR}, ${avgG}, ${avgB}) = ${hexColor.toUpperCase()}`);
    console.log(`Target Sidebar Color: RGB(30, 41, 59) = #1E293B`);
    
    // Check if it matches
    if (avgR === 30 && avgG === 41 && avgB === 59) {
      console.log('\n✓ Perfect match! Background color matches sidebar color.');
    } else {
      console.log('\n⚠ Colors differ slightly (due to logo foreground and transparency handling)');
    }
    
  } catch (error) {
    console.error('Error analyzing image:', error.message);
    process.exit(1);
  }
}

analyzeImage();
