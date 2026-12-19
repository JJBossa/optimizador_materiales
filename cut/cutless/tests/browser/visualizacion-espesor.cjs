/* Recorrido CL-01C con las cuentas y fichas sintéticas del fixture CL-01A. */
const assert = require('node:assert/strict');
const {readFileSync, writeFileSync} = require('node:fs');
const {join} = require('node:path');
const {chromium} = require('playwright');

const base = process.env.CUTLESS_TEST_BASE;
const fixture = JSON.parse(readFileSync(process.env.CUTLESS_TEST_FIXTURE, 'utf8'));
const evidencia = process.env.CUTLESS_TEST_EVIDENCE;
assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);

async function iniciarSesion(page, usuario) {
  const url = base + fixture.login;
  await page.goto(url);
  const csrf = await page.locator('form.login-form [name="csrfmiddlewaretoken"]').inputValue();
  const respuesta = await page.request.post(url, {
    headers: {Referer: url}, maxRedirects: 0,
    form: {username: usuario.nombre, password: process.env.CUTLESS_TEST_PASSWORD, csrfmiddlewaretoken: csrf},
  });
  assert.equal(respuesta.status(), 302);
  await page.goto(base + fixture.inicio);
}

async function capturar(locator, destino) {
  if (evidencia && destino) await locator.screenshot({path: join(evidencia, destino), animations: 'disabled'});
}

async function descargar(page, selector, extension, guardar) {
  const href = await page.locator(selector).first().getAttribute('href');
  const respuesta = await page.request.get(base + href);
  assert.equal(respuesta.status(), 200);
  const buffer = await respuesta.body();
  const firma = {pdf: '%PDF', png: '\x89PNG', xlsx: 'PK'}[extension];
  assert.equal(buffer.toString('latin1', 0, firma.length), firma);
  if (evidencia && guardar) writeFileSync(join(evidencia, `plan.${extension}`), buffer);
}

async function crear(page, caso) {
  const [ancho, alto, anchoPieza, altoPieza] = caso.medidas;
  await page.locator('#unidad_medida_selector').selectOption(caso.unidad);
  await page.locator('#ancho_tablero').fill(ancho);
  await page.locator('#alto_tablero').fill(alto);
  await page.locator('#id_espesor_mm').fill(caso.espesor);
  await page.locator('[name="nombre_optimizacion"]').fill('Plan de prueba CL-01C');
  await page.locator('[name="form-0-nombre"]').fill('Puerta');
  await page.locator('[name="form-0-ancho"]').fill(anchoPieza);
  await page.locator('[name="form-0-alto"]').fill(altoPieza);
  await page.locator('[name="form-0-cantidad"]').fill('3');
  await page.getByRole('button', {name: 'Generar plan de corte', exact: true}).click();
  await page.waitForURL(/\/resultado\/\d+\//);
}

async function recorrer(page, caso) {
  const usuario = fixture.usuarios[caso.costos ? 'costos' : 'sin_costos'];
  const esperado = caso.espesor ? `${caso.espesor} mm` : 'No especificado';
  const celda = caso.espesor || esperado;
  const dimensiones = `${caso.medidas[0]} × ${caso.medidas[1]} ${caso.unidad}`;
  await iniciarSesion(page, usuario);
  assert.equal(await page.locator('#material_select').count(), caso.costos ? 1 : 0);
  await crear(page, caso);
  const resultado = page.url();
  const id = await page.locator('#modalTablero').getAttribute('data-result-id');
  const plano = page.locator('.cut-layout').first();
  const sinDesborde = () => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
  assert.ok(await sinDesborde());

  assert.equal(await plano.locator('.board-thickness strong').innerText(), esperado);
  assert.deepEqual(await plano.locator('.cut-key-data dd').allTextContents().then(items => items.slice(0, 2)), [dimensiones, esperado]);
  assert.deepEqual(await plano.locator('.cut-technical dd').allTextContents().then(items => items.slice(0, 2)), [dimensiones, esperado]);
  assert.ok((await plano.locator('svg.board-drawing .board-dimensions').textContent()).includes(caso.unidad));
  assert.equal(await plano.locator('svg.board-drawing').getByText(/Espesor/).count(), 0);
  assert.equal((await plano.locator('.board-pieces tbody td').nth(3).textContent()).trim(), `Espesor (mm)${celda}`);
  if (!caso.movil && !caso.costos) await capturar(plano, 'resultado-escritorio.png');
  if (caso.movil && !caso.costos) await capturar(plano.locator('.cut-drawing-card'), 'resultado-movil.png');

  await plano.getByRole('button', {name: /Abrir visor del tablero/}).click();
  const visor = page.locator('#modalTablero.show');
  await visor.waitFor();
  assert.equal(await visor.locator('#board-viewer-thickness strong').innerText(), esperado);
  assert.equal(await visor.locator('svg.board-drawing').count(), 1);
  if (evidencia && caso.movil && !caso.costos) {
    await page.screenshot({path: join(evidencia, 'visor-movil.png'), animations: 'disabled'});
  }
  await visor.getByRole('button', {name: 'Ampliar tablero'}).click();
  assert.equal(await visor.locator('#board-zoom-value').innerText(), '125%');
  await visor.getByRole('button', {name: 'Volver al resultado'}).click();
  await visor.waitFor({state: 'hidden'});

  const guardar = !caso.movil && !caso.costos;
  await descargar(page, '[data-descarga="pdf"]', 'pdf', guardar);
  await descargar(page, '[data-descarga="excel"]', 'xlsx', guardar);
  await descargar(page, '[data-descarga="png"]', 'png', guardar);
  const print = await page.getByRole('link', {name: 'Imprimir', exact: true}).getAttribute('href');
  await page.goto(base + print);
  assert.ok(await sinDesborde());
  await page.emulateMedia({media: 'print'});
  assert.equal(await page.locator('.print-board-header dd').first().innerText(), dimensiones);
  assert.equal(await page.locator('.print-board-header dd').last().innerText(), esperado);
  assert.equal(await page.locator('.print-pieces-table').getByRole('columnheader', {name: 'Espesor (mm)'}).innerText(), 'Espesor (mm)');
  if (evidencia && guardar) await page.pdf({path: join(evidencia, 'impresion.pdf'), preferCSSPageSize: true});
  await page.emulateMedia({media: 'screen'});

  await page.goto(base + '/cutless/historial/');
  const abrir = page.locator(`[data-history-board-id="${id}"]`);
  const tarjeta = abrir.locator('xpath=..');
  assert.ok((await tarjeta.innerText()).includes(`Espesor de tablero: ${esperado}`));
  await abrir.click();
  await page.locator('#history-board-thickness strong').waitFor();
  assert.equal(await page.locator('#history-board-thickness strong').innerText(), esperado);
  assert.equal(await page.locator('#history-board-canvas svg.board-drawing').count(), 1);
  if (guardar) await capturar(page.locator('#modalImagen .history-landscape-main'), 'visor-historial.png');

  for (const ruta of ['editar', 'duplicar']) {
    await page.goto(`${base}/cutless/${ruta}/${id}/`);
    assert.equal(await page.locator('#id_espesor_mm').inputValue(), caso.espesor);
  }
  await page.goto(resultado);
  assert.equal(await page.locator('.board-thickness strong').first().innerText(), esperado);
  console.log(`${caso.movil ? 'Móvil' : 'Escritorio'}, ${caso.costos ? 'con' : 'sin'} costos, ${caso.unidad}, ${esperado}: correcto`);
}

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CUTLESS_CHROMIUM || '/usr/bin/chromium',
    args: ['--no-sandbox', '--ignore-certificate-errors'],
  });
  const metros = {unidad: 'm', medidas: ['1,22', '2,44', '0,4', '0,5'], espesor: '11,1'};
  const casos = [
    {...metros, movil: false, costos: false},
    {unidad: 'mm', medidas: ['1220', '2440', '400', '500'], espesor: '18', movil: false, costos: true},
    {...metros, movil: true, costos: false},
    {unidad: 'cm', medidas: ['122', '244', '40', '50'], espesor: '', movil: true, costos: true},
  ];
  try {
    for (const caso of casos) {
      const context = await browser.newContext({
        viewport: caso.movil ? {width: 390, height: 844} : {width: 1440, height: 1100},
        isMobile: caso.movil, hasTouch: caso.movil, locale: 'es-CL', reducedMotion: 'reduce',
      });
      try {
        const page = await context.newPage();
        page.setDefaultTimeout(12000);
        const errores = [];
        page.on('pageerror', error => errores.push(error.message));
        await recorrer(page, caso);
        assert.deepEqual(errores, []);
      } finally {
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
