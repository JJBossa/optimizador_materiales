(() => {
    const selector = 'svg[data-remnant-font-cap]';
    const minimo = 9;
    const factorReferencia = 1.2;
    const contexto = document.createElement('canvas').getContext('2d');
    if (!contexto || !window.ResizeObserver) return;

    const anchos = new Map();
    const observados = new Set();

    function anchoPorPixel(texto, familia, peso) {
        const fuente = `${peso} 100px ${familia}`;
        const clave = `${fuente}\n${texto}`;
        if (!anchos.has(clave)) {
            contexto.font = fuente;
            anchos.set(clave, contexto.measureText(texto).width / 100);
        }
        return anchos.get(clave);
    }

    function ajustar(svg) {
        if (!svg.getClientRects().length) return;
        const matriz = svg.getScreenCTM();
        if (!matriz) return;
        // El SVG conserva su proporción. La matriz incluye los márgenes de la vista y el zoom del visor.
        const escala = Math.hypot(matriz.a, matriz.b);
        if (!escala) return;
        const maximo = Math.max(minimo, Number(svg.dataset.remnantFontCap) * escala);
        const familia = getComputedStyle(svg).fontFamily;

        for (const marcador of svg.querySelectorAll('[data-remnant-marker]')) {
            const rectangulo = marcador.querySelector('rect');
            const ancho = rectangulo.width.baseVal.value * escala;
            const alto = rectangulo.height.baseVal.value * escala;
            const rotulo = marcador.querySelector('[data-remnant-label]');
            const referencia = rotulo.firstElementChild;
            const medidas = referencia.nextElementSibling;
            const anchoTexto = Math.max(anchoPorPixel(medidas.textContent, familia, 400),
                factorReferencia * anchoPorPixel(referencia.textContent, familia, 700));
            const horizontal = Math.min(.9 * ancho / anchoTexto, .35 * alto, maximo);
            const vertical = Math.min(.9 * alto / anchoTexto, .35 * ancho, maximo);
            const tamano = Math.max(horizontal, vertical) / escala;
            const hayMedidas = Math.max(horizontal, vertical) >= minimo;
            const girar = hayMedidas ? vertical > horizontal : rotulo.hasAttribute('data-remnant-vertical');
            const separacion = hayMedidas ? .67 * tamano : 0;
            const tamanoReferencia = hayMedidas ? factorReferencia * tamano
                : Math.min(Number(rotulo.dataset.remnantLabel), factorReferencia * maximo / escala);

            if (girar) rotulo.setAttribute('transform', 'rotate(-90)');
            else rotulo.removeAttribute('transform');
            referencia.setAttribute('font-size', tamanoReferencia);
            referencia.setAttribute('y', -separacion);
            if (hayMedidas) {
                medidas.setAttribute('font-size', tamano);
                medidas.setAttribute('y', separacion);
                medidas.removeAttribute('display');
            } else {
                medidas.setAttribute('display', 'none');
            }
        }
    }

    const tamanos = new ResizeObserver(entradas => entradas.forEach(({target}) => ajustar(target)));

    function observar(svg) {
        if (!svg) return;
        observados.add(svg);
        tamanos.observe(svg);
    }

    document.querySelectorAll(selector).forEach(observar);

    // Los visores sustituyen el SVG al abrir, cambiar de tablero o cargar un plano histórico.
    for (const lienzo of document.querySelectorAll('#board-canvas, #history-board-canvas')) {
        let dibujo = lienzo.querySelector(selector);
        new MutationObserver(() => {
            if (dibujo) {
                tamanos.unobserve(dibujo);
                observados.delete(dibujo);
            }
            dibujo = lienzo.querySelector(selector);
            observar(dibujo);
        }).observe(lienzo, {childList: true});
    }

    document.fonts?.ready.then(() => {
        anchos.clear();
        observados.forEach(ajustar);
    });
})();
