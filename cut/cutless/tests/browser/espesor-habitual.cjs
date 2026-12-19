/* Recorridos de medidas habituales y validación de entradas con fichas sintéticas. */
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {chromium} = require('playwright');

const base = process.env.CUTLESS_TEST_BASE;
const fixture = JSON.parse(readFileSync(process.env.CUTLESS_TEST_FIXTURE, 'utf8'));
assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
const presets = [
  ['osb-122x244', 'OSB (122×244 cm)', '122', '244', '11,1'],
  ['mdf-122x244', 'MDF (122×244 cm)', '122', '244', '18'],
  ['mdf-183x244', 'MDF (183×244 cm)', '183', '244', '18'],
  ['melamina-183x244', 'Melamina (183×244 cm)', '183', '244', '18'],
  ['contrachapado', 'Contrachapado (122×244 cm)', '122', '244', '15'],
  ['tablero-152x244', 'Tablero (152×244 cm)', '152', '244', '18'],
];

const campoEspesor = page => page.getByLabel('Espesor de tablero (mm)', {exact:true});
const textoBoton = page => page.locator('#tableros-dropdown').textContent();
async function login(page, usuario) {
  const url = base + fixture.login;
  await page.goto(url);
  const csrf = await page.locator('form.login-form [name="csrfmiddlewaretoken"]').inputValue();
  const response = await page.request.post(url, {
    headers: {Referer: url}, maxRedirects: 0,
    form: {username: usuario.nombre, password: process.env.CUTLESS_TEST_PASSWORD, csrfmiddlewaretoken: csrf},
  });
  assert.equal(response.status(), 302);
  await page.goto(base + fixture.inicio);
  await page.getByRole('heading', {name: 'Plan de corte', exact: true}).waitFor();
}

async function verificarDisposicion(page, movil) {
  const cuadro = async selector => {
    const caja = await page.locator(selector).boundingBox();
    assert.ok(caja, selector);
    return caja;
  };
  const [ancho, alto, espesor, sierra, giro] = await Promise.all(
    ['#ancho_tablero', '#alto_tablero', '#id_espesor_mm', '#margen_corte', '#permitir_rotacion'].map(cuadro),
  );
  if (movil) {
    assert.ok(ancho.y < alto.y && alto.y < espesor.y && espesor.y < sierra.y && sierra.y < giro.y);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
  } else {
    assert.ok(ancho.x < alto.x && espesor.x < sierra.x);
    assert.ok(Math.abs(ancho.y - alto.y) <= 1 && Math.abs(espesor.y - sierra.y) <= 1);
    assert.ok(alto.y < espesor.y && sierra.y < giro.y);
  }
}

async function elegir(page, clave, etiqueta) {
  await page.locator('#tableros-dropdown').click();
  const opcion = page.locator(`[data-medida="${clave}"]`);
  if (etiqueta) assert.equal((await opcion.innerText()).replace(/\s+/g, ' ').trim(), etiqueta);
  await opcion.click();
}

async function capturar(page, nombre) {
  if (process.env.CUTLESS_TEST_EVIDENCE) {
    await page.screenshot({path: join(process.env.CUTLESS_TEST_EVIDENCE, nombre), animations: 'disabled'});
  }
}

async function pegar(campo, texto) {
  await campo.evaluate(async (input, valor) => {
    await navigator.clipboard.writeText(valor);
    input.dataset.pegado = 'pendiente';
    input.addEventListener('paste', () => { input.dataset.pegado = 'recibido'; }, {once: true});
  }, texto);
  await campo.press('Control+v');
  await campo.page().waitForFunction(input => input.dataset.pegado === 'recibido', await campo.elementHandle());
}

async function verificarEntradaTablero(page, probarPegado = false) {
  for (const selector of ['#ancho_tablero', '#alto_tablero', '#id_espesor_mm', '#margen_corte']) {
    const campo = page.locator(selector);
    const original = await campo.inputValue();
    assert.equal(await campo.getAttribute('inputmode'), 'decimal', selector);
    await campo.fill('12,34');
    await campo.press('End');
    await campo.pressSequentially('e +-.,');
    assert.equal(await campo.inputValue(), '12,34', selector);
    await page.keyboard.insertText('３');
    assert.equal(await campo.inputValue(), '12,34', selector);

    await campo.press('Home');
    await campo.press('ArrowRight');
    await campo.press('Delete');
    await campo.press('2');
    await campo.press('End');
    await campo.press('Backspace');
    assert.equal(await campo.inputValue(), '12,3', selector);

    await campo.press('Control+a');
    await page.keyboard.insertText('.5');
    assert.equal(await campo.inputValue(), '.5', selector);
    await campo.press('Control+a');
    await campo.press('Backspace');
    assert.equal(await campo.inputValue(), '', selector);

    if (probarPegado) {
      await campo.fill('12,3');
      await campo.press('Control+a');
      for (const invalido of ['1e3', '+12', '-12', '12,3.4', '12,,3', '1 234', '12\n34']) {
        await pegar(campo, invalido);
        assert.equal(await campo.inputValue(), '12,3', selector);
        assert.deepEqual(await campo.evaluate(input => [input.selectionStart, input.selectionEnd]), [0, 4]);
      }
      await pegar(campo, '13.5');
      assert.equal(await campo.inputValue(), '13.5', selector);
      await campo.press('Control+a');
      await pegar(campo, '12,34');
      assert.equal(await campo.inputValue(), '12,34', selector);

      // Imita una sustitución que el navegador no deje cancelar.
      await campo.evaluate(input => {
        input.setSelectionRange(1, 4);
        const options = {bubbles: true, inputType: 'insertReplacementText', data: 'x'};
        input.dispatchEvent(new InputEvent('beforeinput', options));
        input.value = '1x4';
        input.dispatchEvent(new InputEvent('input', options));
      });
      assert.equal(await campo.inputValue(), '12,34', selector);
      assert.deepEqual(await campo.evaluate(input => [input.selectionStart, input.selectionEnd]), [1, 4]);
    }
    await campo.fill(original);
  }
}

async function recorrer(page, usuario, movil, conCostos) {
  await login(page, usuario);
  const biblioteca = page.locator('#material_select');
  assert.equal(await biblioteca.count(), conCostos ? 1 : 0);
  if (!conCostos) {
    assert.deepEqual(JSON.parse(await page.locator('#materiales-data').textContent()), {});
    assert.doesNotMatch(await page.locator('#medidas-pred-container').innerText(), /22,9|459876/);
  }

  await verificarDisposicion(page, movil);
  const espesor = campoEspesor(page);
  assert.equal(await espesor.inputValue(), '');
  assert.equal(await textoBoton(page), 'Elegir medidas habituales');
  for (const [clave, nombre, ancho, alto, valor] of presets) {
    await elegir(page, clave, `${nombre} · ${valor} mm`);
    assert.equal(await page.locator('#ancho_tablero').inputValue(), ancho);
    assert.equal(await page.locator('#alto_tablero').inputValue(), alto);
    assert.equal(await espesor.inputValue(), valor);
    assert.equal(await textoBoton(page), `${nombre.replace('×', ' × ')} · ${valor} mm`);
  }

  await elegir(page, 'contrachapado');
  await espesor.fill('');
  assert.equal(await textoBoton(page), 'Contrachapado (122 × 244 cm) · No especificado');
  assert.ok(await page.locator('#tableros-dropdown').evaluate(button => button.scrollWidth <= button.clientWidth));

  await elegir(page, 'osb-122x244');
  if (movil && !conCostos) {
    await espesor.scrollIntoViewIfNeeded();
    await capturar(page, 'movil-sin-costos.png');
  }
  if (!movil && conCostos) {
    await page.locator('#tableros-dropdown').click();
    await capturar(page, 'escritorio-medidas.png');
    await page.locator('#tableros-dropdown').click();
  }
  await verificarEntradaTablero(page, true);
  await elegir(page, 'osb-122x244');
  await page.locator('#ancho_tablero').pressSequentially('x');
  assert.equal(await espesor.inputValue(), '11,1');
  assert.equal(await page.locator('#medida_habitual').inputValue(), 'osb-122x244');
  await page.locator('#ancho_tablero').fill('123');
  assert.equal(await espesor.inputValue(), '');
  assert.equal(await page.locator('#medida_habitual').inputValue(), '');
  assert.equal(await textoBoton(page), 'Elegir medidas habituales');

  await elegir(page, 'osb-122x244');
  await espesor.fill('9.50');
  assert.equal(await espesor.inputValue(), '9.50');
  assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 9,5 mm');
  await espesor.fill('9,5');
  await page.locator('#ancho_tablero').fill('123');
  assert.equal(await espesor.inputValue(), '9,5');
  assert.equal(await textoBoton(page), 'Elegir medidas habituales');

  await page.locator('#unidad_medida_selector').selectOption('m');
  await elegir(page, 'mdf-122x244', 'MDF (1,22×2,44 m) · 18 mm');
  assert.equal(await page.locator('#ancho_tablero').inputValue(), '1.22');
  assert.equal(await espesor.inputValue(), '18');
  assert.equal(await textoBoton(page), 'MDF (1,22 × 2,44 m) · 18 mm');
  await page.locator('#unidad_medida_selector').selectOption('cm');
  assert.equal(await espesor.inputValue(), '18');
  assert.equal(await textoBoton(page), 'Elegir medidas habituales');
  await elegir(page, 'mdf-122x244');
  assert.equal(await textoBoton(page), 'MDF (122 × 244 cm) · 18 mm');

  if (conCostos) {
    await page.locator('#btnCostosToggle').click();
    await biblioteca.selectOption(fixture.material_privado);
    assert.equal(await espesor.inputValue(), '22,9');
    assert.equal(await page.locator('#medida_habitual').inputValue(), '');
    assert.equal(await textoBoton(page), 'Elegir medidas habituales');
    await biblioteca.selectOption('');
    assert.equal(await espesor.inputValue(), '');
    await elegir(page, 'osb-122x244');
    assert.equal(await espesor.inputValue(), '11,1');
  }

  for (const ruta of [usuario.editar, usuario.duplicar]) {
    await page.goto(base + ruta);
    await verificarDisposicion(page, movil);
    assert.equal(await espesor.inputValue(), '8,4');
    assert.equal(await page.locator('#medida_habitual').inputValue(), 'osb-122x244');
    assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 8,4 mm');
    await espesor.fill('6,35');
    assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 6,35 mm');
    await espesor.fill('8,4');
    if (!movil && conCostos && ruta === usuario.editar) {
      await espesor.scrollIntoViewIfNeeded();
      await capturar(page, 'escritorio-edicion.png');
    }
    await verificarEntradaTablero(page);
  }

  await page.goto(base + usuario.editar);
  // Simula que el cliente se salta el filtro y recupera el texto enviado con el error.
  const [formularioInvalido] = await Promise.all([
    page.waitForNavigation(),
    page.locator('#optimizacion-form').evaluate(form => {
      form.elements.namedItem('espesor_mm').value = '1e3';
      HTMLFormElement.prototype.submit.call(form);
    }),
  ]);
  assert.equal(formularioInvalido.status(), 200);
  await page.getByText('Ingresa un espesor positivo en mm con hasta tres decimales.', {exact: true}).waitFor();
  assert.equal(await espesor.inputValue(), '1e3');
  assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · No especificado');
  await espesor.press('End');
  await espesor.press('Backspace');
  assert.equal(await espesor.inputValue(), '1e');
  await espesor.press('Backspace');
  assert.equal(await espesor.inputValue(), '1');
  assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 1 mm');

  // Una pieza más grande que el tablero es válida como entrada, pero el servidor rechaza el plan.
  await espesor.fill('7,3');
  await page.locator('[name="form-0-ancho"]').fill('130');
  await page.locator('[name="form-0-alto"]').fill('250');
  const [rechazo] = await Promise.all([
    page.waitForResponse(r => r.url() === base + usuario.editar && r.request().method() === 'POST'),
    page.getByRole('button', {name: 'Actualizar optimización'}).click(),
  ]);
  assert.equal(rechazo.status(), 200);
  await page.getByText(/NO CABE/, {exact: false}).first().waitFor();
  await page.waitForLoadState('domcontentloaded');
  assert.equal(await espesor.inputValue(), '7,3');
  assert.equal(await page.locator('#medida_habitual').inputValue(), 'osb-122x244');
  assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 7,3 mm');
  await page.goto(base + usuario.editar);
  assert.equal(await espesor.inputValue(), '8,4');
  assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 8,4 mm');
  console.log(`${movil ? 'Móvil' : 'Escritorio'}, ${conCostos ? 'con' : 'sin'} costos: seis fichas y entradas correctas`);
}

async function editarFicha(page, nombre, espesor) {
  const url = base + fixture.materiales[nombre];
  await page.goto(url);
  await page.getByLabel('Espesor (mm)', {exact: true}).fill(espesor);
  const [guardado] = await Promise.all([
    page.waitForResponse(r => r.url() === url && r.request().method() === 'POST'),
    page.locator('form:has([name="espesor_mm"]) button[type="submit"]').click(),
  ]);
  assert.equal(guardado.status(), 302);
}

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CUTLESS_CHROMIUM || '/usr/bin/chromium',
    args: ['--no-sandbox', '--ignore-certificate-errors'],
  });
  try {
    for (const movil of [false, true]) {
      for (const conCostos of [true, false]) {
        const context = await browser.newContext({
          viewport: movil ? {width: 390, height: 844} : {width: 1440, height: 1100},
          isMobile: movil, hasTouch: movil,
          permissions: ['clipboard-read', 'clipboard-write'],
        });
        try {
          const page = await context.newPage();
          page.setDefaultTimeout(12000);
          const errores = [];
          page.on('pageerror', error => errores.push(error.message));
          await recorrer(page, fixture.usuarios[conCostos ? 'costos' : 'sin_costos'], movil, conCostos);
          assert.deepEqual(errores, []);
        } finally {
          await context.close();
        }
      }
    }
    const admin = await browser.newPage();
    await login(admin, fixture.usuarios.costos);
    await editarFicha(admin, 'OSB', '13,25');
    await editarFicha(admin, 'Tablero', '');
    await admin.close();

    for (const usuario of Object.values(fixture.usuarios)) {
      const page = await browser.newPage();
      await login(page, usuario);
      await elegir(page, 'osb-122x244', 'OSB (122×244 cm) · 13,25 mm');
      assert.equal(await campoEspesor(page).inputValue(), '13,25');
      assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 13,25 mm');
      await elegir(page, 'tablero-152x244', 'Tablero (152×244 cm) · No especificado');
      assert.equal(await campoEspesor(page).inputValue(), '');
      assert.equal(await textoBoton(page), 'Tablero (152 × 244 cm) · No especificado');

      await elegir(page, 'osb-122x244');
      await campoEspesor(page).fill('10,25');
      await page.locator('[name="form-0-ancho"]').fill('40');
      await page.locator('[name="form-0-alto"]').fill('50');
      await page.getByRole('button', {name: 'Generar plan de corte', exact: true}).click();
      await page.waitForURL(/\/resultado\/\d+\//);
      await page.locator('.board-thickness').getByText('10,25 mm', {exact: true}).waitFor();

      await page.goto(base + usuario.duplicar);
      assert.equal(await campoEspesor(page).inputValue(), '8,4');
      assert.equal(await textoBoton(page), 'OSB (122 × 244 cm) · 8,4 mm');
      await page.close();
    }
    console.log('Edición del catálogo y espesor sin especificar: correcto');
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
