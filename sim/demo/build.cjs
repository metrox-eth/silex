// SPDX-License-Identifier: Apache-2.0
// Build a local HTML file with no network requests or web server at runtime.
const path = require('node:path');
const fs = require('node:fs');
const { buildSync } = require('esbuild');
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8');
const licenses = [
  '../../NOTICE',
  '../../LICENSE',
  '../../LICENSE-HARDWARE',
  '../../licenses/unitree.txt',
  '../../licenses/normacore.txt',
  '../../licenses/three.txt',
];
const credits = licenses
  .map((name) => read(name))
  .join('\n\n')
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;');
const js = buildSync({
  absWorkingDir: __dirname,
  entryPoints: ['app.mjs'],
  bundle: true,
  write: false,
  loader: { '.glb': 'binary' },
  minify: true,
  legalComments: 'inline',
  target: 'es2022',
  nodePaths: (process.env.NODE_PATH || '').split(path.delimiter).filter(Boolean),
}).outputFiles[0].text;
const full = read('template.html')
  .replace('<!--CREDITS-->', () => credits)
  .replace('<!--BUNDLE-->', () => js.replace(/<\/script/gi, '<\\/script'));
fs.writeFileSync(path.resolve(process.argv[2] || path.join(__dirname, 'SILEX-Farm.html')), full);
