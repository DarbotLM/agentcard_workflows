'use strict';
document.querySelectorAll('.ocr-choice:not(.ocr-zoom) select').forEach(select => {
  const capture = select.closest('.ocr-capture');
  const overlay = capture.querySelector('.ocr-overlay');
  const boxes = Array.from(overlay.querySelectorAll('rect'));
  select.addEventListener('change', () => {
    const hasSelection = select.value !== '' && Number(select.value) < boxes.length;
    overlay.classList.toggle('has-selection', hasSelection);
    boxes.forEach((box, i) => box.classList.toggle('highlighted', hasSelection && i === Number(select.value)));
    if (hasSelection) capture.querySelector('.ocr-toggle').checked = true;
  });
});

document.querySelectorAll('.ocr-zoom:not(.reader-zoom) select').forEach(select => {
  const frame = select.closest('.ocr-capture').querySelector('.ocr-frame');
  select.addEventListener('change', () => {
    const scale = [1, 2, 3].includes(Number(select.value)) ? Number(select.value) : 1;
    frame.style.setProperty('--ocr-width', scale * 100 + '%');
  });
});

document.querySelectorAll('.reader-zoom select').forEach(select => {
  const frame = select.closest('.ocr-capture').querySelector('.ocr-frame');
  const update = () => {
    const v = select.value;
    const value = v === 'fit' ? '100%' : v === 'native' ? 'var(--ocr-native)' :
      ['1.5','2','3'].includes(v) ? 'calc(var(--ocr-native) * ' + v + ')' : 'var(--ocr-native)';
    frame.style.setProperty('--ocr-width', value);
  };
  select.addEventListener('change', update);
  update();
});
