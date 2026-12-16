// Recria somente os quatro lançadores. Os pacotes publicados são as entradas do processo.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdtempSync, copyFileSync, unlinkSync, rmdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const raiz = resolve(aqui, '../..');
const { chromium } = createRequire(join(raiz, 'aplicativo/package.json'))('playwright');
const csc = join(process.env.SystemRoot, 'Microsoft.NET/Framework64/v4.0.30319/csc.exe');
const svg = readFileSync(join(raiz, 'docs/imagens/atualizapf.svg'), 'utf8').trim();
const pasta = join(raiz, 'downloads');
const somas = readFileSync(join(pasta, 'SHA256SUMS.txt'), 'utf8').trim().split(/\r?\n/);
const versao = JSON.parse(readFileSync(join(raiz, 'aplicativo/package.json'), 'utf8')).version;
const demo = JSON.parse(readFileSync(join(raiz, 'demonstracao/package.json'), 'utf8')).version.replace(/-demo$/, '');
const entradas = [
  ['AtualizaPF', 'Abrir o AtualizaPF', '', ''],
  ['Instalar', 'Instalar o AtualizaPF', '#289d57', 'M26 20v9m-4-4 4 4 4-4m-9 7h10'],
  ['Demo', 'Demonstração do AtualizaPF', '#e48c15', 'M23 21l8 5-8 5z'],
  ['Desinstalar', 'Desinstalar o AtualizaPF', '#d43a3a', 'M22 22l8 8m0-8-8 8'],
];

function pacote(nome) {
  const hash = createHash('sha256').update(readFileSync(join(pasta, nome))).digest('hex');
  if (!somas.some(linha => linha.trim().split(/\s+/).join(' ') === hash + ' ' + nome))
    throw new Error('Confira a versão e o SHA-256 de ' + nome);
  return hash;
}
if (![versao, demo].every(v => /^\d+\.\d+\.\d+$/.test(v))) throw Error('Versão inválida.');
const instalador = 'AtualizaPF-v' + versao + '-instalador-win-x64.exe';
const amostra = 'AtualizaPF-Demo-v' + demo + '-win-x64.zip';
const constantes = [
  'internal static class Versao {',
  ' public const string Instalador = "' + instalador + '";',
  ' public const string HashInstalador = "' + pacote(instalador) + '";',
  ' public const string Demo = "' + amostra + '";',
  ' public const string HashDemo = "' + pacote(amostra) + '";',
  '}'
].join('\n');
pacote('AtualizaPF-v' + versao + '-win-x64.zip');

async function icone(page, nome, cor, desenho) {
  const selo = '<circle cx="26" cy="26" r="9.4" fill="' + cor + '" stroke="white" stroke-width="1.2"/>' +
    '<path d="' + desenho + '" stroke="white" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="' +
    (nome === 'Demo' ? 'white' : 'none') + '"/>';
  const vetor = cor ? svg.replace('</svg>', selo + '</svg>') : svg;
  const tamanhos = [16, 24, 32, 48, 64, 128, 256];
  const cabecalho = Buffer.alloc(6 + 16 * tamanhos.length);
  cabecalho.writeUInt16LE(1, 2);
  cabecalho.writeUInt16LE(tamanhos.length, 4);
  let pos = cabecalho.length;
  const imagens = [];
  await page.setContent('<style>body{margin:0}svg{width:100vw;height:100vh;display:block}</style>' + vetor);
  for (const [i, n] of tamanhos.entries()) {
    await page.setViewportSize({width:n, height:n});
    const png = await page.screenshot({omitBackground:true});
    const offset = 6 + 16 * i;
    cabecalho[offset] = cabecalho[offset+1] = n % 256;
    cabecalho.writeUInt16LE(1, offset+4);
    cabecalho.writeUInt16LE(32, offset+6);
    cabecalho.writeUInt32LE(png.length, offset+8);
    cabecalho.writeUInt32LE(pos, offset+12);
    pos += png.length;
    imagens.push(png);
  }
  return Buffer.concat([cabecalho, ...imagens]);
}

const tmp = mkdtempSync(join(tmpdir(), 'PF-lancadores-'));
const temporarios = new Set();
function arquivo(nome) {
  const p = join(tmp, nome);
  temporarios.add(p);
  return p;
}
const browser = await chromium.launch({channel:'msedge', headless:true});
try {
  const page = await browser.newPage({offline:true});
  for (const [nome, descricao, cor, desenho] of entradas) {
    writeFileSync(arquivo('icone.ico'), await icone(page, nome, cor, desenho));
    writeFileSync(arquivo('Versao.cs'), [
      'using System.Reflection;',
      '[assembly: AssemblyTitle("' + descricao + '")]',
      '[assembly: AssemblyProduct("AtualizaPF")]',
      '[assembly: AssemblyVersion("' + versao + '.0")]',
      constantes
    ].join('\n'));
    execFileSync(csc, ['/nologo','/codepage:65001','/target:winexe','/platform:x64','/optimize+',
      '/define:'+nome.toUpperCase(),'/win32icon:'+arquivo('icone.ico'),'/out:'+arquivo(nome+'.exe'),
      '/r:System.IO.Compression.dll','/r:System.Windows.Forms.dll',
      join(aqui,'Lancador.cs'),arquivo('Versao.cs')], {stdio:'inherit',windowsHide:true});
  }
  for (const [nome] of entradas) copyFileSync(arquivo(nome+'.exe'),join(raiz,nome+'.exe'));
} finally {
  await browser.close();
  for (const p of temporarios) {
    try { unlinkSync(p); } catch (e) { if (e.code!=='ENOENT') throw e; }
  }
  rmdirSync(tmp);
}
