(() => {
  const key = 'tohesar-cover-seen';
  const type = performance.getEntriesByType('navigation')[0]?.type;
  const root = document.documentElement;
  const setSeenClass = () => root.classList.add('cover-seen');

  function hasSeenCover() {
    try { return sessionStorage.getItem(key) === '1'; }
    catch { return false; }
  }

  if (type === 'reload') {
    try { sessionStorage.removeItem(key); } catch {}
  } else if (hasSeenCover()) {
    setSeenClass();
  }
  history.scrollRestoration = 'manual';

  addEventListener('pagehide', () => {
    const content = document.getElementById('content');
    if (!content) return;
    const header = document.querySelector('.site-header');
    const offset = Math.max(0, -(content.getBoundingClientRect().top - header.offsetHeight));
    try {
      sessionStorage.setItem(key, '1');
      history.replaceState({...history.state, journalOffset: offset}, '');
    } catch {}
  });

  addEventListener('pageshow', event => {
    if (event.persisted || type === 'back_forward') {
      setSeenClass();
      scrollTo({top: history.state?.journalOffset || 0, behavior: 'instant'});
    } else if (type === 'reload' && !location.hash) {
      scrollTo({top: 0, behavior: 'instant'});
    }
  });
})();
