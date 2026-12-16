import { build } from 'esbuild';
import { writeFileSync, mkdirSync, readFileSync } from 'node:fs';
const result = await build({
  entryPoints: ['src/main.tsx'],
  jsx: 'automatic',
  minify: true,
  bundle: true,
  write: false,
  target: 'es2021',
  legalComments: 'inline',
});
const js = result.outputFiles[0].text;
const css = ['style','production','performance'].map(name=>readFileSync('src/'+name+'.css','utf8')).join('\n');
const html =
  '<!doctype html><html lang="pt-BR" data-pref="Sistema"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data:; base-uri \'none\'; form-action \'none\'; connect-src \'none\'"><title>AtualizaPF</title><style>' +
  css +
  '</style></head><body><div id="root"></div><script>' +
  js +
  '</script></body></html>';
if (Buffer.byteLength(html) > 1900000) throw Error('HTML excede o limite da janela');
mkdirSync('dist', { recursive: true });
writeFileSync('dist/index.html', html);
