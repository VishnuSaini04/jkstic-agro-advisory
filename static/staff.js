const decision = document.querySelector('[name="decision"]');
if (decision) {
  const field = document.querySelector('.correction');
  function updateCorrection() {
    const needed = decision.value === 'corrected';
    field.hidden = !needed;
    field.querySelector('input').required = needed;
    field.querySelector('input').disabled = !needed;
  }
  decision.addEventListener('change', updateCorrection);
  updateCorrection();
}
window.addEventListener('pageshow', event => {
  if (event.persisted) location.reload();
});
