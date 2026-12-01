// Checks an app's web identity (KVG_Standards web-app-identity.md). Run: node --test scripts/web-app-identity.test.js
// WEB_ROOT = the folder the web server serves as its root (default public); HEAD_HTML = the page whose <head> carries
// the tags (default index.html; for a server-rendered app point it at the template, or at a saved copy of the response).
// For the "served without sign-in" rule, also add a test in the app's own server tests that requests the links below
// with no session and expects 200 and the right content type.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const root = path.join(__dirname, '..');
const WEB_ROOT = path.resolve(root, process.env.WEB_ROOT || 'public');
const HEAD_HTML = path.resolve(root, process.env.HEAD_HTML || 'index.html');
const html = fs.readFileSync(HEAD_HTML, 'utf8');

const tags = (name) => [...html.matchAll(new RegExp(`<${name}\\b[^>]*>`, 'gi'))].map((m) => m[0]);
const attr = (tag, name) => (tag.match(new RegExp(`\\b${name}\\s*=\\s*["']([^"']*)["']`, 'i')) || [])[1];
const link = (rel) => tags('link').filter((t) => (attr(t, 'rel') || '').split(/\s+/).includes(rel));
const meta = (name) => (tags('meta').find((t) => attr(t, 'name') === name) || '');
const file = (href) => path.join(WEB_ROOT, href.split('?')[0].replace(/^\//, ''));

test('head links resolve to files', () => {
  for (const rel of ['apple-touch-icon', 'manifest', 'icon']) {
    const found = link(rel);
    assert.ok(found.length > 0, `no <link rel="${rel}"> in ${HEAD_HTML}`);
    for (const t of found) assert.ok(fs.existsSync(file(attr(t, 'href'))), `${rel} href ${attr(t, 'href')} does not exist under ${WEB_ROOT}`);
  }
});

test('apple-touch-icon is 180x180 with no transparency', async () => {
  const m = await sharp(file(attr(link('apple-touch-icon')[0], 'href'))).metadata();
  assert.strictEqual(`${m.width}x${m.height}`, '180x180');
  assert.strictEqual(m.hasAlpha, false, 'iOS fills alpha with black: flatten onto a solid background');
});

test('manifest has the required fields and icons that exist at the right size', async () => {
  const man = JSON.parse(fs.readFileSync(file(attr(link('manifest')[0], 'href')), 'utf8'));
  for (const k of ['name', 'short_name', 'start_url', 'background_color', 'theme_color']) assert.ok(man[k], `manifest.${k} missing`);
  assert.strictEqual(man.display, 'standalone');
  const sized = async (size, purpose) => {
    const icon = man.icons.find((i) => i.sizes === size && (i.purpose || 'any') === purpose);
    assert.ok(icon, `manifest has no ${size} icon with purpose ${purpose}`);
    const m = await sharp(file(icon.src)).metadata();
    assert.strictEqual(`${m.width}x${m.height}`, size);
  };
  await sized('192x192', 'any');
  await sized('512x512', 'any');
  await sized('512x512', 'maskable');
});

test('favicon exists', () => {
  assert.ok(fs.existsSync(path.join(WEB_ROOT, 'favicon.ico')) || link('icon').length > 0, 'no favicon.ico and no icon link');
});

test('iOS meta tags and one app name', () => {
  const man = JSON.parse(fs.readFileSync(file(attr(link('manifest')[0], 'href')), 'utf8'));
  assert.ok(meta('apple-mobile-web-app-capable') && meta('mobile-web-app-capable'), 'capable meta tags missing');
  assert.ok(meta('apple-mobile-web-app-status-bar-style'), 'status-bar-style meta missing');
  assert.ok(meta('theme-color'), 'theme-color meta missing');
  assert.match(attr(meta('viewport'), 'content') || '', /width=device-width/);
  assert.strictEqual(attr(meta('apple-mobile-web-app-title'), 'content'), man.name, 'apple-mobile-web-app-title must equal manifest name');
  const title = (html.match(/<title>([^<]*)<\/title>/i) || [])[1] || '';
  assert.ok(title.includes(man.short_name) || title.includes(man.name), `<title> "${title}" does not carry the app name`);
});
