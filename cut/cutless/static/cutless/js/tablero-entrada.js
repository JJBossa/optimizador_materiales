/* Filtra la edición, dejando la validación de la medida al formulario. */
(() => {
  const fields = document.querySelectorAll('#ancho_tablero, #alto_tablero, #id_espesor_mm, #margen_corte');
  const decimalEnEdicion = /^[0-9]*(?:[.,][0-9]*)?$/;

  for (const field of fields) {
    let previous;
    function remember() {
      previous = {
        value: field.value,
        start: field.selectionStart,
        end: field.selectionEnd,
        direction: field.selectionDirection,
      };
    }
    function accepts(text) {
      const {value, start, end} = previous;
      return decimalEnEdicion.test(value.slice(0, start) + text + value.slice(end));
    }

    remember();
    field.addEventListener('focus', remember);
    // Los selectores de medidas, materiales y unidades también escriben valores.
    field.form.addEventListener('change', () => queueMicrotask(remember));

    field.addEventListener('beforeinput', event => {
      remember();
      if (event.inputType?.startsWith('insert') && typeof event.data === 'string' && !accepts(event.data)) {
        event.preventDefault();
      }
    });
    field.addEventListener('paste', event => {
      remember();
      // Revisa el texto completo antes de que el input pueda descartar saltos de línea.
      if (event.clipboardData && !accepts(event.clipboardData.getData('text/plain'))) {
        event.preventDefault();
      }
    });
    field.addEventListener('input', event => {
      // Permite borrar incluso cuando una respuesta del servidor trae un valor inválido.
      if (event.inputType?.startsWith('delete') || decimalEnEdicion.test(field.value)) {
        remember();
        return;
      }
      // Algunas entradas móviles o de autocompletado no se pueden cancelar en beforeinput.
      const {value, start, end, direction} = previous;
      field.value = value;
      field.setSelectionRange(start, end, direction);
      event.stopPropagation();
    }, true);
  }
})();
