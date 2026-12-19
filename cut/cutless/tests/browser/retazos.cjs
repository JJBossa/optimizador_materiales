/* Recorrido de etiquetas con las cuentas sintéticas del fixture CL-01A. */
const assert = require('node:assert/strict');
const {mkdirSync, readFileSync, writeFileSync} = require('node:fs');
const {join} = require('node:path');
const {chromium} = require('playwright');

const base = process.env.CUTLESS_TEST_BASE;
const fixture = JSON.parse(readFileSync(process.env.CUTLESS_TEST_FIXTURE, 'utf8'));
const evidence = process.env.CUTLESS_TEST_EVIDENCE;
assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
if (evidence) mkdirSync(evidence, {recursive: true});

async function login(page, user) {
    const url = base + fixture.login;
    await page.goto(url);
    const csrf = await page.locator('form.login-form [name="csrfmiddlewaretoken"]').inputValue();
    const response = await page.request.post(url, {maxRedirects: 0, headers: {Referer: url},
        form: {username: user.nombre, password: process.env.CUTLESS_TEST_PASSWORD, csrfmiddlewaretoken: csrf}});
    assert.equal(response.status(), 302);
}

async function createPlan(page, costs) {
    const url = base + fixture.inicio;
    await page.goto(url);
    const csrf = await page.locator('#optimizacion-form [name="csrfmiddlewaretoken"]').inputValue();
    const fields = {
        csrfmiddlewaretoken: csrf, unidad_medida: 'cm', ancho: 122, alto: 244,
        nombre_optimizacion: 'Estantes y revestimiento', margen_corte: 3,
        espesor_mm: costs ? '11,1' : '18', 'form-TOTAL_FORMS': 5, 'form-INITIAL_FORMS': 0,
    };
    if (costs) {
        fields.material = fixture.materiales.OSB.split('/').filter(Boolean).at(-1);
        fields.precio_tablero = 25000;
    }
    const pieces = [
        ['Lateral', 80, 65, 3], ['Revestimiento', 85, 45, 2], ['Repisa', 30, 140, 1],
        ['Panel', 60, 185, 1], ['Soporte', 45, 45, 2],
    ];
    pieces.forEach(([nombre, ancho, alto, cantidad], i) =>
        Object.entries({nombre, ancho, alto, cantidad}).forEach(([k, v]) => { fields[`form-${i}-${k}`] = v; }));
    const response = await page.request.post(url, {form: fields, maxRedirects: 0, headers: {Referer: url}});
    assert.equal(response.status(), 302, 'El formulario debe generar un resultado');
    const result = response.headers().location;
    await page.goto(base + result);
    return result;
}

async function screenshot(locator, name, style) {
    if (evidence) await locator.screenshot({path: join(evidence, name), animations: 'disabled', style});
}

async function download(label, page, name) {
    const [file] = await Promise.all([page.waitForEvent('download'), label.click()]);
    const pdf = readFileSync(await file.path());
    assert.equal(pdf.toString('ascii', 0, 4), '%PDF');
    if (evidence && name) await file.saveAs(join(evidence, name));
}

async function exportExamples(page) {
    if (!evidence) return;
    for (const [type, filename] of [
        ['pdf', 'plan-identificado.pdf'], ['excel', 'tabla-retazos.xlsx'], ['png', 'plano-identificado.png'],
    ]) {
        const route = await page.locator(`[data-descarga="${type}"]`).first().getAttribute('href');
        const response = await page.request.get(base + route);
        assert.equal(response.status(), 200);
        writeFileSync(join(evidence, filename), await response.body());
    }
}

async function run(browser, mobile) {
    const costs = !mobile;
    const mode = mobile ? 'movil' : 'escritorio';
    const context = await browser.newContext({
        viewport: mobile ? {width: 390, height: 844} : {width: 1440, height: 1100},
        isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1,
        reducedMotion: 'reduce', ignoreHTTPSErrors: true,
    });
    try {
        const page = await context.newPage();
        const user = fixture.usuarios[costs ? 'costos' : 'sin_costos'];
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await login(page, user);
        const result = await createPlan(page, costs);
        const board = page.locator('.board-card').first();
        const scraps = board.locator('.cut-remnants');
        await scraps.getByText('R01', {exact: true}).waitFor();
        assert.equal(await board.locator('.result-costs').count(), costs ? 1 : 0);
        assert.equal(await board.locator('[data-remnant-marker="R01"]').count(), 1);
        const firstId = await scraps.locator('.remnant-ref').first().getAttribute('title');
        assert.match(firstId, /OPT-\d+-V[\dA-F]{16}-T01-R01/);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
        const width = scraps.getByRole('textbox', {name: 'Ancho mínimo (cm)'});
        await width.fill('999');
        assert.equal(await scraps.locator('tbody tr:visible').count(), 0);
        assert.match(await scraps.locator('[data-remnant-filtered]').innerText(), /Ningún retazo/);
        assert.equal(await board.locator('.remnant-filtered').count(), await scraps.locator('tbody tr').count());
        await width.fill('20,5');
        assert.ok(await scraps.locator('tbody tr:visible').count() > 0);
        await width.clear();
        await width.blur();

        await screenshot(mobile ? scraps : board.locator('.cut-main'), `resultado-${mode}.png`,
            mobile ? '.navbar-custom { visibility: hidden !important; }' : undefined);
        await board.getByRole('button', {name: /Abrir visor del tablero/}).click();
        const viewer = page.locator('#modalTablero.show');
        await viewer.getByRole('button', {name: 'Ampliar tablero'}).click();
        assert.equal(await viewer.locator('#board-zoom-value').innerText(), '125%');
        assert.equal(await viewer.locator('.remnant-ref').first().getAttribute('title'), firstId);
        await viewer.getByRole('button', {name: 'Tablero siguiente'}).click();
        assert.match(await viewer.locator('.remnant-ref').first().getAttribute('title'), /-T02-R01$/);
        await viewer.getByRole('button', {name: 'Volver al resultado'}).click();
        await viewer.waitFor({state:'hidden'});
        if (costs) await exportExamples(page);

        await page.goto(base + '/cutless/historial/');
        const id = result.split('/').filter(Boolean).at(-1);
        await page.locator(`[data-history-board-id="${id}"]`).click();
        const history = page.locator('#modalImagen.show');
        await history.locator('.remnant-ref').first().waitFor();
        assert.equal(await history.locator('.remnant-ref').first().getAttribute('title'), firstId);
        if (costs) await screenshot(history.locator('.history-landscape-main'), 'visor-historial.png');
        await history.getByRole('link', {name: 'Imprimir etiquetas'}).click();

        const form = page.locator('[data-remnant-selection]');
        await form.locator('[name="retazos"]').first().check();
        assert.equal(await form.locator('[data-remnant-selection-count]').innerText(), '1 seleccionados');
        const button = form.getByRole('button', {name: 'Descargar etiquetas PDF'});
        await download(button, page, costs ? 'etiqueta-individual.pdf' : null);
        await form.locator('[name="retazos"]').last().check();
        await download(button, page, null);
        await form.getByRole('checkbox', {name: 'Seleccionar todos los visibles'}).check();
        assert.equal(await form.locator('[name="retazos"]:checked').count(), await form.locator('[name="retazos"]').count());
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
        if (costs) await screenshot(page.locator('.remnant-label-page'), 'seleccion-etiquetas.png');
        await download(button, page, costs ? 'etiquetas-multiples.pdf' : null);
        assert.deepEqual(errors, []);
        console.log(`Retazos y etiquetas correctos en ${mode} (${costs ? 'con' : 'sin'} costos)`);
    } finally {
        await context.close();
    }
}

(async () => {
    const browser = await chromium.launch({executablePath: process.env.CUTLESS_CHROMIUM || '/usr/bin/chromium',
        args: ['--no-sandbox']});
    try {
        await run(browser, false);
        await run(browser, true);
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
