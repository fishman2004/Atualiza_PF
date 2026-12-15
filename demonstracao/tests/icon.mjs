import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { writeFileSync } from 'node:fs';
const b = await chromium.launch({ channel: 'msedge' });
try {
  const page = await b.newPage({ offline: true, viewport: { width: 256, height: 256 } });
  await page.goto(pathToFileURL(resolve('dist/index.html')).href);
  await page.evaluate(() => {
    let mark = document.querySelector('.mark').cloneNode(true);
    document.head.innerHTML = '';
    document.body.style.margin = '0';
    document.body.replaceChildren(mark);
  });
  let sizes = [16, 24, 32, 48, 64, 128, 256];
  let header = Buffer.alloc(6 + sizes.length * 16);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(sizes.length, 4);
  const parts = [header];
  let pos = header.length;
  for (const [i, width] of sizes.entries()) {
    await page.locator('svg').evaluate((e, s) => {
      e.setAttribute('width', s);
      e.setAttribute('height', s);
    }, width);
    const image = await page.screenshot({
      omitBackground: true,
      clip: { x: 0, y: 0, height: width, width },
    });
    const k = 6 + 16 * i;
    header[k] = header[k + 1] = width % 256;
    header.writeUInt16LE(1, k + 4);
    header.writeUInt16LE(32, k + 6);
    header.writeUInt32LE(image.length, k + 8);
    header.writeUInt32LE(pos, k + 12);
    pos += image.length;
    parts.push(image);
  }
  writeFileSync('app.ico', Buffer.concat(parts));
} finally {
  await b.close();
}
