(() => {
  const cover = document.querySelector('.salt');
  const seen = () => document.documentElement.classList.contains('cover-seen');
  if (!cover || seen()) return;

  const video = cover.querySelector('video');
  const play = cover.querySelector('.salt-play');
  const sound = cover.querySelector('.salt-audio');
  const portrait = matchMedia('(orientation: portrait)');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const save = navigator.connection?.saveData;
  let requested = !reduce.matches && !save;
  let visible = true;
  const source = () => '/creative/salt/' + (portrait.matches ? 'portrait' : 'scope') + '.mp4';
  let height = cover.offsetHeight;
  let frame = 0;

  function controls() {
    const mode = video.ended ? 'replay' : video.paused ? 'play' : 'pause';
    play.dataset.mode = mode;
    play.setAttribute('aria-label', {play:'재생',pause:'일시 정지',replay:'다시 재생'}[mode]);
    sound.setAttribute('aria-pressed', String(!video.muted));
  }

  // The type belongs to the two exterior shots, even after seeking or pausing.
  function ease(x) {
    const k = Math.min(1, Math.max(0, x));
    return k*k*(3-2*k);
  }
  function paint() {
    frame = 0;
    if (seen() || !visible || document.hidden) return;
    const t = video.error ? 0 : video.currentTime;
    const travel = reduce.matches ? 0 : Math.min(1, Math.max(0, scrollY / height));
    const reveal = 1 - ease((t-2.47)/.96) + ease((t-8.96)/1.55);
    const ink = reveal * (1-ease(travel/.45));
    const variable = (key,value) => cover.style.setProperty('--'+key,value);
    variable('cue', (1-ease(travel/.23)).toFixed(3));
    variable('paper-edge', ease(travel/.60).toFixed(3));
    variable('title', ink.toFixed(3));
    variable('focus', reduce.matches ? '0px' : (9*(1-ink)).toFixed(2)+'px');
    variable('spread', reduce.matches ? 1 : (1 + .046*(1-ink)).toFixed(3));
    variable('glow', reduce.matches ? 0 : (.64*Math.exp(-(((t-8.76)/.24)**2))).toFixed(3));
    variable('drift', (height*.29*travel).toFixed(1)+'px');
    variable('exposure', (1-ease((travel-.04)/.94)).toFixed(3));
    cover.classList.toggle('is-inside', t>=3.48 && t<8.75);
    // Stable frames need no extra work while the hardware decoder is running.
    if (!video.paused && (t>=2.35 && t<3.58 || t>=8.07 && t<10.63)) schedule();
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(paint);
  }
  function start() {
    if (!visible || document.hidden || seen() || !requested || video.error) return;
    if (!video.getAttribute('src')) {
      video.src = source();
    }
    video.play().catch(error => {
      if (error.name !== 'AbortError') requested = false;
      controls();
    });
  }
  function updateVisibility() {
    const next = !seen() && !document.hidden && scrollY < height;
    if (next !== visible) {
      visible = next;
      if (!visible) video.pause();
      else start();
    }
    if (visible) schedule();
  }
  cover.querySelector('.salt-down').addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const main = document.getElementById('content');
    main.tabIndex = -1;
    main.focus({preventScroll:true});
    scrollTo({top:cover.offsetTop+height, behavior:reduce.matches ? 'instant' : 'smooth'});
  });
  play.addEventListener('click', () => {
    requested = video.paused;
    if (requested) start();
    else video.pause();
  });
  sound.addEventListener('click', () => {
    video.muted = !video.muted;
    if (!video.muted && video.paused) {
      requested = true;
      start();
    }
    controls();
  });
  video.addEventListener('playing', () => {
    cover.classList.add('is-ready');
    controls();
    schedule();
  });
  video.addEventListener('timeupdate', schedule);
  video.addEventListener('seeked', schedule);
  video.addEventListener('pause', controls);
  video.addEventListener('volumechange', controls);
  video.addEventListener('ended', () => {
    requested = false;
    controls();
    schedule();
  });
  video.addEventListener('error', () => {
    cover.classList.remove('is-ready','is-inside');
    play.hidden = sound.hidden = true;
    requested = false;
    schedule();
  });
  portrait.addEventListener('change', () => {
    if (!video.src || seen() || video.error) return;
    const time = video.currentTime;
    cover.classList.remove('is-ready');
    video.src = source();
    video.addEventListener('loadedmetadata', () => {
      video.currentTime = Math.min(time,video.duration-.05);
    }, {once:true});
    video.addEventListener('seeked', () => {
      cover.classList.add('is-ready');
      schedule();
    }, {once:true});
    video.load();
    start();
  });
  reduce.addEventListener('change', () => {
    if (reduce.matches) { requested = false; video.pause(); }
    schedule();
  });
  addEventListener('resize', () => {
    height = cover.offsetHeight;
    updateVisibility();
  });
  addEventListener('scroll', updateVisibility, {passive:true});
  document.addEventListener('visibilitychange', updateVisibility);
  addEventListener('pagehide', () => { visible = false; video.pause(); });
  addEventListener('pageshow', updateVisibility);
  controls();
  play.hidden = sound.hidden = false;
  updateVisibility();
  start();
})();