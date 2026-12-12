(() => {
  const buttons = [...document.querySelectorAll('[data-filter]')];
  const items = [...document.querySelectorAll('[data-topic]')];
  buttons.forEach(button => button.addEventListener('click', () => {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    let lead = null;
    for (const item of items) {
      item.hidden = button.dataset.filter !== 'all' && item.dataset.topic !== button.dataset.filter;
      if (!item.querySelector('.news-item__plate')) continue;
      if (!lead && !item.hidden) lead = item;
      item.classList.toggle('news-item--illustrated', item === lead);
      item.classList.toggle('news-item--photograph', item !== lead);
    }
    if (lead && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      lead.animate?.([{opacity:.6, transform:'translateY(6px)'}, {opacity:1, transform:'none'}],
                     {duration:380, easing:'ease-out'});
    }
    document.querySelector('#news-count').textContent = `${items.filter(item => !item.hidden).length}개의 기록`;
  }));
})();
