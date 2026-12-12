/* Native scrolling and navigation remain available with no JS, motion, or storage. */
(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const article = document.querySelector('article[data-story]');
  const ease = 'cubic-bezier(.22,.75,.2,1)';
  const animate = (node, frames, duration) => {
    if (!reduced.matches && node.animate) return node.animate(frames, {duration, easing:ease});
  };

  // Give a single photograph a shared identity only when both ends use that story.
  function pairPhoto(event, other) {
    const transition = event.viewTransition;
    if (!transition) return;
    // A navigation may opt out while this document is being restored.
    transition.ready.catch(() => {});
    if (!other || reduced.matches) return;
    const path = new URL(other).pathname;
    let image = [...document.querySelectorAll('.news-item__plate a,.story-next')]
      .find(link => link.pathname === path)?.querySelector('img');
    if (!image && article && (path === '/journal/' || path === '/journal/news/' ||
        (event.type === 'pagereveal' && path.startsWith('/journal/news/')))) {
      image = article.querySelector('.story-visual img');
    }
    if (!image || !image.complete || !image.naturalWidth) return;
    const rect = image.getBoundingClientRect();
    if (rect.bottom < 70 || rect.top >= innerHeight || !rect.width) return;
    image.style.viewTransitionName = 'cover-print';
    transition.finished.finally(() => image.style.removeProperty('view-transition-name')).catch(() => {});
  }
  addEventListener('pageswap', e => pairPhoto(e, e.activation?.entry?.url));
  addEventListener('pagereveal', e => pairPhoto(e, window.navigation?.activation?.from?.url));

  // One frame per scroll event batch. Only transform the few photographs in view.
  const tracked = new Set();
  const clamp = n => Math.min(1,Math.max(0,n));
  const mast = document.querySelector('.mast-signature img');
  const line = article && document.createElement('span');
  if (line) {
    line.hidden = reduced.matches;
    line.className = 'reading-line';
    line.setAttribute('aria-hidden','true');
    document.querySelector('.site-header').append(line);
  }
  let frame = 0;
  function draw() {
    frame = 0;
    if (reduced.matches) return;
    const height = innerHeight;
    const end = article ? article.getBoundingClientRect().bottom + scrollY : 0;
    const positions = [...tracked].map(node => [node,node.getBoundingClientRect()]);
    if (line) line.style.transform = 'scaleX(' + clamp(scrollY / Math.max(1,end-height)) + ')';
    if (mast) {
      const departure = clamp(scrollY / 165);
      mast.style.setProperty('--drift', -Math.min(26, innerWidth * .045) * departure + 'px');
    }
    for (const [node,rect] of positions) {
      if (node.matches('.design-print')) {
        const distance = clamp((height - rect.top) / (height + rect.height));
        node.style.setProperty('--magnification', (1 + .075 * (1 - distance) ** 2).toFixed(4));
      } else if (node.matches('.story-detail')) {
        const progress = clamp((height - rect.top) / (height * .62));
        const eased = progress * progress * (3 - 2 * progress);
        node.style.setProperty('--approach', eased.toFixed(4));
      } else if (node.matches('.story-inset,.next-print')) {
        // Unfold the edges over the first third of the viewport, then hold still.
        const remaining = clamp((rect.top / height - .56) / .44);
        node.style.setProperty('--edge-inset', (remaining ** 2 * 12).toFixed(2) + '%');
      } else if (node.matches('.story-visual')) {
        const passed = clamp((68 - rect.top) / rect.height);
        node.style.setProperty('--exit-light', (passed ** 2 * .8).toFixed(3));
      } else {
        const departure = clamp((68 - rect.top) / rect.height);
        node.style.setProperty('--magnification', (1 + departure * .09).toFixed(4));
        node.style.setProperty('--veil', (departure ** 2 * .78).toFixed(3));
      }
    }
  }
  function schedule() {
    if (!frame && !reduced.matches) frame = requestAnimationFrame(draw);
  }
  if ('IntersectionObserver' in window) {
    const photos = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) tracked.add(entry.target);
        else tracked.delete(entry.target);
      }
      schedule();
    });
    document.querySelectorAll('.feature-image,.next-print,.story-visual,.story-detail,.design-print').forEach(node => photos.observe(node));

    // Nothing starts hidden. Fast swipes, restored scroll positions and keyboard jumps
    // go straight to fully readable text instead of waiting for a reveal.
    const reveal = new IntersectionObserver(entries => {
      for (const {target,isIntersecting,boundingClientRect} of entries) {
        if (!isIntersecting) continue;
        reveal.unobserve(target);
        if (boundingClientRect.top < innerHeight * .66 || reduced.matches) continue;
        if (target.matches('.news-item__plate,.design-print')) {
          animate(target, [
            {clipPath:'inset(0 5% 0 5%)',transform:'translateY(18px)',opacity:.62},
            {clipPath:'inset(0)',transform:'none',opacity:1}
          ],760);
        } else {
          animate(target, [
            {transform:'translateY(13px)',opacity:.45,filter:'blur(2.4px)'},
            {transform:'none',opacity:1,filter:'blur(0px)'}
          ],580);
        }
      }
    },{rootMargin:'0px 0px -18px'});
    document.querySelectorAll('.feature-copy h2,.story-body h2,.next-copy,.news-item__plate,.mini-display__catalogue a,.design-print')
      .forEach(node => reveal.observe(node));
  }
  addEventListener('scroll',schedule,{passive:true});
  addEventListener('resize',schedule);
  addEventListener('pageshow',schedule);
  if (article && 'ResizeObserver' in window) new ResizeObserver(schedule).observe(article);
  reduced.addEventListener('change', () => {
    if (line) line.hidden = reduced.matches;
    schedule();
  });
  schedule();

  const room = document.querySelector('.photo-room');
  if (!room?.showModal) return;
  const prints = [...article.querySelectorAll('a.story-print')];
  const photo = room.querySelector('img');
  const caption = room.querySelector('figcaption');
  const controls = room.querySelector('nav');
  controls.hidden = prints.length < 2;
  const stage = room.querySelector('.photo-stage');
  const zoom = room.querySelector('.photo-zoom');
  function setZoom(enlarged) {
    room.classList.toggle('zoomed',enlarged);
    zoom.setAttribute('aria-pressed', String(enlarged));
    zoom.textContent = enlarged ? '축소 －' : '확대 ＋';
    stage.scrollLeft = enlarged ? (stage.scrollWidth - stage.clientWidth) / 2 : 0;
    stage.scrollTop = enlarged ? (stage.scrollHeight - stage.clientHeight) / 2 : 0;
  }
  zoom.addEventListener('click', () => setZoom(!room.classList.contains('zoomed')));
  let active = 0;
  let opener;
  function show(index, opening=false) {
    active = (index + prints.length) % prints.length;
    const source = prints[active];
    const img = source.querySelector('img');
    const origin = img.getBoundingClientRect();
    setZoom(false);
    photo.src = img.currentSrc || img.src;
    room.style.setProperty('--reflected-light','url("'+photo.src+'")');
    photo.alt = img.alt;
    photo.width = +img.getAttribute('width');
    photo.height = +img.getAttribute('height');
    caption.textContent = source.nextElementSibling.querySelector('div').firstChild.textContent;
    controls.querySelector('span').textContent = (active+1)+' / '+prints.length;
    if (opening) {
      opener = source;
      room.showModal();
      const target = photo.getBoundingClientRect();
      const dx = origin.left + (origin.width-target.width)/2 - target.left;
      const dy = origin.top + (origin.height-target.height)/2 - target.top;
      const scale = origin.width / Math.min(target.width, target.height * img.naturalWidth/img.naturalHeight);
      if (Number.isFinite(scale)) animate(photo, [
        {transform:'translate('+dx+'px,'+dy+'px) scale('+scale+')'}, {transform:'none'}
      ],470);
    } else {
      animate(photo,[{opacity:.35,filter:'blur(5px)'},{opacity:1,filter:'blur(0px)'}],360);
    }
  }
  prints.forEach((source,index) => {
    source.setAttribute('aria-haspopup','dialog');
    source.addEventListener('click', e => {
      if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if (!source.querySelector('img').naturalWidth) return;
      e.preventDefault();
      show(index,true);
    });
  });
  controls.querySelectorAll('button').forEach((button,i) => button.addEventListener('click',()=>show(active + (i ? 1 : -1))));
  room.addEventListener('keydown', e => {
    if (!controls.hidden && ['ArrowLeft','ArrowRight'].includes(e.key)) {
      e.preventDefault();
      show(active + (e.key === 'ArrowLeft' ? -1 : 1));
    }
  });
  // Native pinch zoom remains available. Only a deliberate horizontal swipe changes plates.
  let touch, swiped = false;
  const figure = room.querySelector('figure');
  figure.addEventListener('touchstart', e => {
    swiped = false;
    touch = !room.classList.contains('zoomed') && !controls.hidden && e.touches.length === 1 ? e.touches[0] : null;
  }, {passive:true});
  figure.addEventListener('touchend', e => {
    if (!touch || e.touches.length || window.visualViewport?.scale > 1.01) return;
    const dx = e.changedTouches[0].clientX - touch.clientX;
    const dy = e.changedTouches[0].clientY - touch.clientY;
    touch = null;
    if (Math.abs(dx) > Math.max(48,Math.abs(dy)*1.6)) {
      swiped = true;
      show(active + (dx < 0 ? 1 : -1));
    }
  }, {passive:true});
  figure.addEventListener('click', () => {
    if (room.classList.contains('zoomed')) setZoom(false);
    else if (!swiped && !(window.visualViewport?.scale > 1.01)) room.close();
    swiped = false;
  });
  room.addEventListener('close',()=>opener?.focus({preventScroll:true}));
})();
