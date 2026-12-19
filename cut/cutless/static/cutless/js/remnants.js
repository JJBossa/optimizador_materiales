(() => {
    const number = new Intl.NumberFormat('es-CL', {maximumSignificantDigits: 9});
    const minimum = input => Number(input.value.trim().replace(',', '.'));

    function drawing(section) {
        return section.closest('.cut-main, .board-canvas-section, .history-landscape-main');
    }

    function updateSelection(form) {
        if (!form) return;
        const options = [...form.querySelectorAll('input[name="retazos"]:enabled')];
        const checked = options.filter(option => option.checked).length;
        const control = form.querySelector('[data-remnant-select-all]');
        if (!control) return;
        control.closest('label').hidden = false;
        control.checked = options.length > 0 && checked === options.length;
        control.indeterminate = checked > 0 && !control.checked;
        control.disabled = options.length === 0;
        form.querySelector('[data-remnant-selection-count]').textContent = `${checked} seleccionados`;
    }

    function applyFilter(section) {
        const inputs = [...section.querySelectorAll('[data-remnant-min]')];
        inputs.forEach(input => {
            const value = minimum(input);
            input.setAttribute('aria-invalid', String(!Number.isFinite(value) || value < 0));
        });
        const [width, height] = inputs.map(input => input.getAttribute('aria-invalid') === 'true' ? 0 : minimum(input));
        const markers = Array.from(drawing(section)?.querySelectorAll('[data-remnant-marker]') || []);
        const markersByReference = new Map(markers.map(marker => [marker.dataset.remnantMarker, marker]));
        let count = 0;
        let area = 0;
        section.querySelectorAll('[data-remnant-ref]').forEach(row => {
            row.hidden = Number(row.dataset.width) < width || Number(row.dataset.height) < height;
            const option = row.querySelector('input[name="retazos"]');
            if (option) {
                option.disabled = row.hidden;
                if (row.hidden) option.checked = false;
            }
            markersByReference.get(row.dataset.remnantRef)?.classList.toggle('remnant-filtered', row.hidden);
            if (!row.hidden) {
                count += 1;
                area += Number(row.dataset.area);
            }
        });
        const status = section.querySelector('[data-remnant-filtered]');
        status.hidden = !width && !height;
        const unit = section.querySelector('[data-remnant-filters]').dataset.areaUnit;
        status.textContent = count
            ? `${count} visibles · ${number.format(area)} ${unit}`
            : 'Ningún retazo cumple las dimensiones mínimas.';
        updateSelection(section.closest('[data-remnant-selection]'));
    }

    document.addEventListener('input', ({target}) => {
        if (target.matches('[data-remnant-min]')) applyFilter(target.closest('[data-remnant-section]'));
    });
    document.addEventListener('click', ({target}) => {
        const clear = target.closest('[data-remnant-clear]');
        if (!clear) return;
        const section = clear.closest('[data-remnant-section]');
        section.querySelectorAll('[data-remnant-min]').forEach(input => { input.value = ''; });
        applyFilter(section);
    });
    document.addEventListener('change', ({target}) => {
        const form = target.closest('[data-remnant-selection]');
        if (target.matches('[data-remnant-select-all]')) {
            form.querySelectorAll('input[name="retazos"]:enabled').forEach(option => {
                option.checked = target.checked;
            });
        }
        if (form) updateSelection(form);
    });

    function highlight({target}, active) {
        const ref = target.closest('.remnant-ref');
        if (!ref) return;
        const row = ref.closest('[data-remnant-ref]');
        drawing(row)?.querySelector(`[data-remnant-marker="${row.dataset.remnantRef}"]`)
            ?.classList.toggle('remnant-highlight', active);
    }
    document.addEventListener('focusin', event => highlight(event, true));
    document.addEventListener('focusout', event => highlight(event, false));
    document.addEventListener('pointerover', event => highlight(event, true));
    document.addEventListener('pointerout', event => highlight(event, false));

    function showFilters(root) {
        root.querySelectorAll('[data-remnant-filters]').forEach(filters => { filters.hidden = false; });
    }
    showFilters(document);
    const selectionForm = document.querySelector('[data-remnant-selection]');
    updateSelection(selectionForm);
    selectionForm?.addEventListener('formdata', ({formData}) => {
        formData.set('seleccion', JSON.stringify(formData.getAll('retazos')));
        formData.delete('retazos');
    });
    document.addEventListener('cutless:remnants-ready', ({target}) => {
        showFilters(target);
        target.querySelectorAll('[data-remnant-filters]').forEach(filters => {
            filters.open = false;
            applyFilter(filters.closest('[data-remnant-section]'));
        });
    });
})();
