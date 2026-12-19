/* La selección estándar es explícita: unas medidas iguales no identifican el material. */
(() => {
  function init() {
    const container = document.getElementById('medidas-pred-container');
    const button = document.getElementById('tableros-dropdown');
    const selected = document.getElementById('medida_habitual');
    const width = document.getElementById('ancho_tablero');
    const height = document.getElementById('alto_tablero');
    const unit = document.getElementById('unidad_medida_selector');
    const thickness = document.getElementById('id_espesor_mm');
    const material = document.getElementById('material_select');
    if (!container || !button || !selected || !width || !height || !unit || !thickness) return;

    const options = Array.from(container.querySelectorAll('[data-medida]'));
    const factors = {cm: 1, m: 100, mm: .1, in: 2.54, ft: 30.48};
    const units = window.CutlessUnits;
    const data = JSON.parse(document.getElementById('materiales-data').textContent);
    let thicknessFromPreset = false;

    function refresh() {
      for (const option of options) {
        const ancho = units.fromCm(Number(option.dataset.anchoCm), unit.value);
        const alto = units.fromCm(Number(option.dataset.altoCm), unit.value);
        option.querySelector('[data-medida-dimensiones]').textContent =
          `${option.dataset.nombre} (${ancho}×${alto} ${units.symbol(unit.value)})`.replaceAll('.', ',');
      }
      const option = options.find(item => item.dataset.medida === selected.value);
      const factor = factors[unit.value] || 1;
      const matches = option &&
        Math.abs(Number(width.value.replace(',', '.')) * factor - Number(option.dataset.anchoCm)) <= .01 &&
        Math.abs(Number(height.value.replace(',', '.')) * factor - Number(option.dataset.altoCm)) <= .01;
      if (matches) {
        const dimensions = option.querySelector('[data-medida-dimensiones]').textContent.replace('×', ' × ');
        const mm = Number(thickness.value.replace(',', '.'));
        const label = thickness.validity.valid && Number.isFinite(mm) && mm > 0
          ? `${String(mm).replace('.', ',')} mm` : 'No especificado';
        button.textContent = `${dimensions} · ${label}`;
        button.dataset.tableroSeleccionado = selected.value;
      } else {
        selected.value = '';
        button.textContent = 'Elegir medidas habituales';
        delete button.dataset.tableroSeleccionado;
      }
    }

    function matchLibrary(option) {
      if (!material) return;
      const match = Array.from(material.options).find(item => {
        const candidate = data[item.value];
        return candidate && candidate.nombre.toLowerCase().includes(option.dataset.nombre.toLowerCase()) &&
          Math.abs(candidate.ancho - Number(option.dataset.anchoCm)) <= .01 &&
          Math.abs(candidate.alto - Number(option.dataset.altoCm)) <= .01;
      });
      material.value = match ? match.value : '';
      material.dispatchEvent(new Event('change', {bubbles: true}));
    }

    for (const option of options) option.addEventListener('click', event => {
      event.preventDefault();
      width.value = units.entradaDesdeCm(Number(option.dataset.anchoCm), unit.value);
      height.value = units.entradaDesdeCm(Number(option.dataset.altoCm), unit.value);
      thickness.value = option.dataset.espesorMm;
      thicknessFromPreset = true;
      selected.value = option.dataset.medida;
      window.cambioDesdeDropdown = true;
      try {
        matchLibrary(option);
      } finally {
        window.cambioDesdeDropdown = false;
      }
      width.dispatchEvent(new Event('change', {bubbles: true}));
      height.dispatchEvent(new Event('change', {bubbles: true}));
      refresh();
      if (typeof bootstrap !== 'undefined') bootstrap.Dropdown?.getInstance(button)?.hide();
    });

    material?.addEventListener('change', () => {
      if (window.cambioDesdeDropdown) return;
      selected.value = '';
      thicknessFromPreset = false;
      refresh();
    });
    thickness.addEventListener('input', () => {
      thicknessFromPreset = false;
      refresh();
    });

    function dimensionsChanged() {
      refresh();
      if (!selected.value && thicknessFromPreset) {
        thickness.value = '';
        thicknessFromPreset = false;
      }
    }
    width.addEventListener('input', dimensionsChanged);
    height.addEventListener('input', dimensionsChanged);
    unit.addEventListener('change', () => queueMicrotask(refresh));
    refresh();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
