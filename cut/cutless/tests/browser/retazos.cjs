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

async function createPlan(page, costs, unit) {
    const url = base + fixture.inicio;
    await page.goto(url);
    const csrf = await page.locator('#optimizacion-form [name="csrfmiddlewaretoken"]').inputValue();
    const factor = unit === 'mm' ? 10 : 1;
    const fields = {
        csrfmiddlewaretoken: csrf, unidad_medida: unit, ancho: 122*factor, alto: 244*factor,
        medida_habitual: 'osb-122x244',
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
        Object.entries({nombre, ancho: ancho*factor, alto: alto*factor, cantidad}).forEach(([k, v]) => {
            fields[`form-${i}-${k}`] = v;
        }));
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

async function verificarRotulosCD01(board, medidasVisibles) {
    for (const ref of ['R01', 'R02', 'R03', 'R04']) {
        const marcador = board.locator(`[data-remnant-marker="${ref}"]`);
        const dimensiones = marcador.locator('[data-remnant-dimensions]');
        await dimensiones.waitFor({state: medidasVisibles.includes(ref) ? 'visible' : 'hidden'});
        assert.ok(await marcador.getByText(ref, {exact: true}).isVisible());
    }
    const fuera = await board.locator('[data-remnant-dimensions]:visible').evaluateAll(labels =>
        labels.flatMap(label => {
            const marcador = label.closest('[data-remnant-marker]');
            const rect = marcador.querySelector('rect').getBoundingClientRect();
            const [referencia, dimensiones] = Array.from(label.parentElement.children, nodo => nodo.getBoundingClientRect());
            const dentro = box => box.left >= rect.left-.5 && box.top >= rect.top-.5 &&
                box.right <= rect.right+.5 && box.bottom <= rect.bottom+.5;
            const separadas = referencia.right <= dimensiones.left+.5 || referencia.bottom <= dimensiones.top+.5;
            return dentro(referencia) && dentro(dimensiones) && separadas ? [] : [marcador.dataset.remnantMarker];
        }));
    assert.deepEqual(fuera, [], 'Los dos renglones quedan separados dentro de cada retazo');
}

async function run(browser, mobile) {
    const costs = !mobile;
    const mode = mobile ? 'movil' : 'escritorio';
    const unit = mobile ? 'mm' : 'cm';
    const measures = mobile ? '947 × 617 mm' : '94,7 × 61,7 cm';
    const drawingLabel = '[data-remnant-marker="R02"] [data-remnant-dimensions]';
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
        const result = await createPlan(page, costs, unit);
        const board = page.locator('.board-card').first();
        const scraps = board.locator('.cut-remnants');
        await scraps.getByText('R01', {exact: true}).waitFor();
        assert.equal(await scraps.getByRole('cell', {name: 'OSB', exact: true}).count(), 4);
        assert.equal(await board.locator('.result-costs').count(), costs ? 1 : 0);
        assert.equal(await board.locator('[data-remnant-marker="R01"]').count(), 1);
        await verificarRotulosCD01(board, mobile ? ['R02'] : ['R01', 'R02', 'R03', 'R04']);
        assert.equal(await board.locator(drawingLabel).textContent(), measures);
        const narrow = board.locator('[data-remnant-marker="R01"]');
        assert.match(await narrow.locator('title').textContent(), /R01 · .+ × .+/);
        if (!mobile) {
            assert.equal(await narrow.locator('[data-remnant-label]').getAttribute('transform'), 'rotate(-90)');
            await page.setViewportSize({width: 1280, height: 900});
            await verificarRotulosCD01(board, ['R01', 'R02', 'R03', 'R04']);
            await page.setViewportSize({width: 390, height: 844});
            await verificarRotulosCD01(board, ['R02']);
            await page.setViewportSize({width: 1440, height: 1100});
            await verificarRotulosCD01(board, ['R01', 'R02', 'R03', 'R04']);
        }
        const firstId = await scraps.locator('.remnant-ref').first().getAttribute('title');
        assert.match(firstId, /OPT-\d+-V[\dA-F]{16}-T01-R01/);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
        const width = scraps.getByRole('textbox', {name: `Ancho mínimo (${unit})`});
        const height = scraps.getByRole('textbox', {name: `Alto mínimo (${unit})`});
        const filter = scraps.locator('[data-remnant-filters]');
        assert.equal(await filter.evaluate(el => el.open), false);
        assert.equal(await width.isVisible(), false);
        await filter.locator('summary').click();
        assert.ok(await filter.getByText('Muestra los retazos que cumplen las dimensiones mínimas indicadas').isVisible());
        await width.fill('9999');
        assert.equal(await scraps.locator('tbody tr:visible').count(), 0);
        assert.match(await scraps.locator('[data-remnant-filtered]').innerText(), /Ningún retazo/);
        assert.equal(await board.locator('.remnant-filtered').count(), await scraps.locator('tbody tr').count());
        await width.fill(mobile ? '205' : '20,5');
        assert.ok(await scraps.locator('tbody tr:visible').count() > 0);
        await height.fill('9999');
        assert.equal(await scraps.locator('tbody tr:visible').count(), 0);
        await scraps.getByRole('button', {name: 'Limpiar filtros'}).click();
        assert.equal(await width.inputValue(), '');
        assert.equal(await height.inputValue(), '');
        assert.equal(await board.locator('.remnant-filtered').count(), 0);
        assert.equal(await scraps.locator('tbody tr:visible').count(), await scraps.locator('tbody tr').count());
        assert.equal(await scraps.locator('[data-remnant-filtered]').isVisible(), false);

        await screenshot(mobile ? scraps : board.locator('.cut-main'), `resultado-${mode}.png`,
            mobile ? '.navbar-custom { visibility: hidden !important; }' : undefined);
        await board.getByRole('button', {name: /Abrir visor del tablero/}).click();
        const viewer = page.locator('#modalTablero.show');
        await viewer.locator(drawingLabel).waitFor();
        const narrowInViewer = viewer.locator('[data-remnant-marker="R01"] [data-remnant-dimensions]');
        await narrowInViewer.waitFor({state: mobile ? 'hidden' : 'visible'});
        await viewer.getByRole('button', {name: 'Ampliar tablero'}).click();
        assert.equal(await viewer.locator('#board-zoom-value').innerText(), '125%');
        assert.equal(await viewer.locator(drawingLabel).textContent(), measures);
        assert.equal(await viewer.locator('[data-remnant-filters]').evaluate(el => el.open), false);
        if (mobile) {
            await screenshot(viewer.locator('#board-viewport'), 'plano-movil.png');
            const zoom = viewer.getByRole('button', {name: 'Ampliar tablero'});
            for (let i = 0; i < 3; i++) await zoom.click();
            await narrowInViewer.waitFor();
            await viewer.getByRole('button', {name: 'Ajustar tablero'}).click();
            await narrowInViewer.waitFor({state: 'hidden'});
        }
        assert.equal(await viewer.locator('.remnant-ref').first().getAttribute('title'), firstId);
        await viewer.getByRole('button', {name: 'Tablero siguiente'}).click();
        assert.match(await viewer.locator('.remnant-ref').first().getAttribute('title'), /-T02-R01$/);
        await viewer.getByRole('button', {name: 'Volver al resultado'}).click();
        await viewer.waitFor({state:'hidden'});
        if (costs) await exportExamples(page);

        const printRoute = await page.getByRole('link', {name: 'Imprimir', exact: true}).getAttribute('href');
        await page.goto(base + printRoute);
        await page.emulateMedia({media: 'print'});
        assert.equal(await page.locator(drawingLabel).first().textContent(), measures);
        const printedNarrow = page.locator('[data-remnant-marker="R01"] [data-remnant-dimensions]').first();
        assert.equal(await printedNarrow.textContent(), mobile ? '134 × 1220 mm' : '13,4 × 122 cm');
        assert.equal(await page.locator('[data-remnant-filters]').count(), 0);
        assert.equal(await page.getByRole('link', {name: 'Imprimir etiquetas'}).count(), 0);
        if (costs && evidence) await page.pdf({path: join(evidence, 'impresion.pdf'), preferCSSPageSize: true});
        await page.emulateMedia({media: 'screen'});

        await page.goto(base + '/cutless/historial/');
        const id = result.split('/').filter(Boolean).at(-1);
        const thumbnail = page.locator(`[data-history-board-id="${id}"]`);
        await thumbnail.locator(drawingLabel).waitFor();
        assert.equal(await thumbnail.locator(drawingLabel).textContent(), measures);
        await thumbnail.locator('[data-remnant-marker="R01"] [data-remnant-dimensions]').waitFor({state: 'hidden'});
        await thumbnail.click();
        const history = page.locator('#modalImagen.show');
        await history.locator('.remnant-ref').first().waitFor();
        await history.locator(drawingLabel).waitFor();
        await history.locator('[data-remnant-marker="R01"] [data-remnant-dimensions]')
            .waitFor({state: mobile ? 'hidden' : 'visible'});
        assert.equal(await history.locator('.remnant-ref').first().getAttribute('title'), firstId);
        assert.equal(await history.locator(drawingLabel).textContent(), measures);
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
