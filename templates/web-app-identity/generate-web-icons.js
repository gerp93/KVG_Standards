#!/usr/bin/env node
// Web app identity files from the app's one logo (KVG_Standards web-app-identity.md).
// Copy to scripts/generate-web-icons.js (or fold into scripts/generate-icons.js) and run: npm run icons
//   node scripts/generate-web-icons.js [--logo assets/logo.png] [--out public] [--bg "#081d46"] [--name "App Name"] [--short "App"]
// Needs `sharp`. Writes (into --out, the folder the web server serves as its root):
//   apple-touch-icon.png (180, opaque), favicon.ico, manifest.webmanifest,
//   icons/icon-192.png, icons/icon-512.png, icons/icon-maskable-512.png, icons/favicon-32.png
const sharp = require('sharp');
const fs = require('fs');
const path = require('path');

const arg = (name, fallback) => {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
};
const root = path.join(__dirname, '..');
const LOGO = path.resolve(root, arg('logo', 'assets/logo.png'));
const OUT = path.resolve(root, arg('out', 'public'));
const BG_HEX = arg('bg', '#081d46'); // the app's solid brand colour; theme_color and background_color use it too
const NAME = arg('name', 'App Name');
const SHORT = arg('short', NAME.length > 12 ? NAME.split(' ')[0] : NAME);

const hex = BG_HEX.replace('#', '');
const BG = { r: parseInt(hex.slice(0, 2), 16), g: parseInt(hex.slice(2, 4), 16), b: parseInt(hex.slice(4, 6), 16) };

// Solid square (no alpha) with the logo centred at `pct` of the side. The result has 3 channels, so iOS has nothing to fill black.
async function tile(size, pct) {
  const inner = Math.round(size * pct);
  const art = await sharp(LOGO)
    .resize(inner, inner, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 } })
    .png()
    .toBuffer();
  return sharp({ create: { width: size, height: size, channels: 3, background: BG } })
    .composite([{ input: art, gravity: 'centre' }])
    .removeAlpha()
    .png()
    .toBuffer();
}

// sharp cannot write .ico; an ICO may carry PNG images, so wrap 16/32/48 px PNGs in the container.
function ico(images) {
  const head = Buffer.alloc(6);
  head.writeUInt16LE(1, 2);
  head.writeUInt16LE(images.length, 4);
  let offset = 6 + 16 * images.length;
  const entries = images.map(({ size, buf }) => {
    const e = Buffer.alloc(16);
    e[0] = size === 256 ? 0 : size;
    e[1] = size === 256 ? 0 : size;
    e.writeUInt16LE(1, 4);
    e.writeUInt16LE(32, 6);
    e.writeUInt32LE(buf.length, 8);
    e.writeUInt32LE(offset, 12);
    offset += buf.length;
    return e;
  });
  return Buffer.concat([head, ...entries, ...images.map((i) => i.buf)]);
}

async function main() {
  fs.mkdirSync(path.join(OUT, 'icons'), { recursive: true });
  const write = (rel, buf) => fs.writeFileSync(path.join(OUT, rel), buf);

  write('apple-touch-icon.png', await tile(180, 0.72));
  write('icons/icon-192.png', await tile(192, 0.8));
  write('icons/icon-512.png', await tile(512, 0.8));
  write('icons/icon-maskable-512.png', await tile(512, 0.58)); // artwork inside the maskable safe zone
  write('icons/favicon-32.png', await tile(32, 0.9));
  write('favicon.ico', ico(await Promise.all([16, 32, 48].map(async (size) => ({ size, buf: await tile(size, 0.9) })))));

  write('manifest.webmanifest', JSON.stringify({
    name: NAME,
    short_name: SHORT,
    start_url: '/',
    scope: '/',
    display: 'standalone',
    background_color: BG_HEX,
    theme_color: BG_HEX,
    icons: [
      { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
      { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
      { src: '/icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
    ],
  }, null, 2) + '\n');

  console.log(`Web identity files written to ${OUT}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
