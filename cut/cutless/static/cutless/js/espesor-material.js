(() => {
    const material = document.querySelector('select[data-espesor-material]');
    const espesor = material?.form.elements.namedItem('espesor_mm');
    if (!espesor) return;

    let materialAnterior = material.value;
    material.addEventListener('change', () => {
        if (material.value === materialAnterior) return;
        materialAnterior = material.value;
        if (window.cambioDesdeDropdown) return;
        espesor.value = material.selectedOptions[0]?.dataset.espesorMm ?? '';
    });
})();
