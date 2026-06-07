import sharp from 'sharp';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function checkCornerColors() {
  try {
    const imagePath = path.join(__dirname, 'armukt.jpeg');
    
    // Get metadata
    const metadata = await sharp(imagePath).metadata();
    const w = metadata.width;
    const h = metadata.height;
    
    console.log(`Image size: ${w} x ${h}px\n`);
    
    // Extract corner pixels
    const corners = [
      { name: 'Top-Left', x: 0, y: 0 },
      { name: 'Top-Right', x: w - 1, y: 0 },
      { name: 'Bottom-Left', x: 0, y: h - 1 },
      { name: 'Bottom-Right', x: w - 1, y: h - 1 },
    ];
    
    for (const corner of corners) {
      const pixel = await sharp(imagePath)
        .extract({ left: corner.x, top: corner.y, width: 1, height: 1 })
        .raw()
        .toBuffer();
      
      const r = pixel[0];
      const g = pixel[1];
      const b = pixel[2];
      const hex = `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`.toUpperCase();
      
      console.log(`${corner.name}: RGB(${r}, ${g}, ${b}) = ${hex}`);
    }
    
    // Also check a sample from the bottom edge (should be mostly background)
    console.log('\n--- Sampling bottom-center area (100x100 zone) ---');
    const sample = await sharp(imagePath)
      .extract({ left: w/2 - 50, top: h - 100, width: 100, height: 100 })
      .stats();
    
    const avgR = Math.round(sample.channels[0].mean);
    const avgG = Math.round(sample.channels[1].mean);
    const avgB = Math.round(sample.channels[2].mean);
    const hex = `#${avgR.toString(16).padStart(2, '0')}${avgG.toString(16).padStart(2, '0')}${avgB.toString(16).padStart(2, '0')}`.toUpperCase();
    
    console.log(`Bottom area average: RGB(${avgR}, ${avgG}, ${avgB}) = ${hex}`);
    console.log(`\nTarget sidebar color: RGB(30, 41, 59) = #1E293B`);
    
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
}

checkCornerColors();
