const section = document.querySelector('.product-model');
const button = section.querySelector('[data-product-model]');
const status = section.querySelector('[data-model-status]');

function showError() {
  status.textContent = 'The 3D viewer couldn’t load. You can still browse the product photos above.';
  button.disabled = false;
}

button.hidden = false;
button.addEventListener('click', async () => {
  button.disabled = true;
  status.textContent = 'Loading 3D model…';

  try {
    await import('https://cdn.jsdelivr.net/npm/@google/model-viewer@4.2.0/dist/model-viewer.min.js');
    const viewer = document.createElement('model-viewer');
    viewer.alt = 'Interactive 3D model of the Axe Series LED Spike Light';
    viewer.setAttribute('camera-controls', '');
    viewer.setAttribute('loading', 'eager');
    viewer.setAttribute('touch-action', 'pan-y');
    viewer.setAttribute('aria-describedby', 'product-model-controls');
    viewer.addEventListener('load', () => {
      status.textContent = '';
      button.hidden = true;
    }, { once: true });
    viewer.addEventListener('error', () => {
      viewer.remove();
      button.hidden = false;
      showError();
    }, { once: true });
    viewer.setAttribute('src', button.dataset.productModel);
    section.append(viewer);
  } catch {
    showError();
  }
});
