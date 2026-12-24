(() => {
  'use strict';
  const panel = document.querySelector('.egg-sms');
  if (!panel) return;
  const message = panel.querySelector('#eggbev-sms-message');
  const url = panel.querySelector('#eggbev-sms-url');
  const bubble = panel.querySelector('#eggbev-sms-current');
  if (message && url && bubble) {
    const update = () => {
      const template = message.value;
      const destination = url.value.trim() || '[link do artigo]';
      bubble.textContent = template ? template.split('{link}').join(destination) : 'A mensagem aparece aqui enquanto você edita.';
    };
    message.addEventListener('input', update);
    url.addEventListener('input', update);
  }
  const period = panel.querySelector('#eg-period-select');
  const dates = panel.querySelector('#eg-period-dates');
  if (period && dates) {
    const sync = () => {
      const custom = period.value === 'custom';
      dates.hidden = !custom;
      for (const field of dates.querySelectorAll('input')) {
        field.disabled = !custom;
        field.required = custom;
      }
    };
    sync();
    period.addEventListener('change', sync);
  }
})();