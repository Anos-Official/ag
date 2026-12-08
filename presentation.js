/* No frameworks or network dependencies. All visual assets are loaded from assets/. */
(() => {
  'use strict';
  const stage = document.querySelector('#stage');
  const slides = Array.from(stage.querySelectorAll('.slide'));
  const controls = document.querySelector('#controls');
  const back = document.querySelector('#back');
  const next = document.querySelector('#next');
  const counter = document.querySelector('#counter');
  const warning = document.querySelector('#asset-warning');
  const announce = document.querySelector('#announcement');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const ZOOM_INDEX = slides.findIndex(s => s.id === 'zoom');
  const HOLD_MS = 4000;
  let current = -1, generation = 0, hold = null, controlTimer = null, activeAnimations = [];
  let warningDismissed = false;
  const ease = 'cubic-bezier(.42,0,.58,1)';
  const enterEase = 'cubic-bezier(.16,1,.3,1)';
  function fit() {
    const scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    stage.style.setProperty('--scale', String(scale));
  }
  function motion(el, frames, opts) {
    if (reduced.matches) return null;
    const a = el.animate(frames, { iterations: 1, ...opts });
    activeAnimations.push(a);
    return a;
  }
  function clear() {
    clearTimeout(hold);
    for (const a of activeAnimations) a.cancel();
    activeAnimations = [];
    for (const s of slides) { s.classList.remove('intro-preparing'); s.style.removeProperty('z-index'); s.hidden = true; }
  }
  function finishTransition(out, incoming, g) {
    if (g !== generation) return;
    if (out && out !== incoming) { out.hidden = true; out.style.removeProperty('z-index'); }
    incoming.style.removeProperty('z-index');
    if (incoming.id === 'zoom') {
      hold = setTimeout(() => { if (g === generation) show(ZOOM_INDEX + 1); }, HOLD_MS);
    }
  }
  function animateText(slide, offset = 0) {
    if (reduced.matches) return;
    slide.querySelectorAll('[data-delay]').forEach(t => {
      const dy = t.dataset.motion === 'fade' ? 0 : 18;
      motion(t, [{ opacity: 0, transform: `translateY(${dy}px)` }, { opacity: 1, transform: 'translateY(0)' }], {
        duration: Number(t.dataset.duration) * 1000,
        delay: Number(t.dataset.delay) * 1000 + offset,
        easing: enterEase, fill: 'both'
      });
    });
  }
  /* INTRO_FIX_V2 */
  function decodeIntroImage(img) {
    if (typeof img.decode === 'function') return img.decode().then(() => img.naturalWidth > 0, () => false);
    if (img.complete) return Promise.resolve(img.naturalWidth > 0);
    return new Promise(resolve => {
      img.addEventListener('load', () => resolve(true), {once:true});
      img.addEventListener('error', () => resolve(false), {once:true});
    });
  }
  async function playIntro(incoming, g) {
    // Keep the start frame black until actual image pixels and mask are ready.
    incoming.classList.add('intro-preparing');
    const mask = incoming.querySelector('.intro-mask');
    const right = incoming.querySelector('.intro-right');
    const fallback = incoming.querySelector('.intro-fallback');
    const photo = mask.querySelector('img');
    const rightPhoto = right.querySelector('img');
    const maskCSS = getComputedStyle(mask).maskImage || getComputedStyle(mask).webkitMaskImage;
    const source = maskCSS && maskCSS.match(/^url\((["']?)(.*?)\1\)$/);
    const probe = new Image();
    if (source) probe.src = source[2];
    const readiness = Promise.all([
      decodeIntroImage(photo), decodeIntroImage(rightPhoto),
      source ? decodeIntroImage(probe) : Promise.resolve(false)
    ]);
    let timeout;
    const ready = await Promise.race([readiness, new Promise(resolve => {
      timeout = setTimeout(() => resolve([photo.naturalWidth > 0, rightPhoto.naturalWidth > 0, probe.naturalWidth > 0]), 5000);
    })]);
    clearTimeout(timeout);
    if (g !== generation) return;
    if (!ready[0] || !ready[2]) incoming.classList.add('use-fallback');
    else incoming.classList.remove('use-fallback');
    // Let layout and image decoding settle across a painted frame.
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    if (g !== generation) return;
    const title = incoming.classList.contains('use-fallback') ? fallback : mask;
    incoming.classList.remove('intro-preparing');
    if (!reduced.matches) {
      for (const [el, dx] of [[title, -80], [right, 120]]) {
        motion(el, [
          {opacity:0, transform:`translateX(${dx}px)`},
          {opacity:1, transform:'translateX(0)'}
        ], {delay:150, duration:850, easing:ease, fill:'both'});
      }
      setTimeout(() => finishTransition(null,incoming,g),1035);
    } else finishTransition(null,incoming,g);
  }
  function show(index, initial = false, replay = false) {
    if (!Number.isInteger(index) || index < 0 || index >= slides.length || (index === current && !replay)) return;
    const g = ++generation;
    const old = current;
    const out = slides[old];
    clear();
    current = index;
    const incoming = slides[index];
    incoming.hidden = false;
    counter.textContent = `${index + 1} / ${slides.length}`;
    back.disabled = index === 0;
    next.disabled = index === slides.length - 1;
    announce.textContent = `${index + 1} of ${slides.length}: ${incoming.dataset.title}`;
    document.title = `Afghanistan — ${incoming.dataset.title}`;
    if (!initial) history.replaceState(null, '', '#' + incoming.id);
    let duration = 0;
    if (incoming.id === 'intro') {
      playIntro(incoming,g);
      preload(index+1);
      return;
    } else if (out && out.id === 'map' && incoming.id === 'zoom' && !reduced.matches) {
      // Interpolate only ONE raster layer, not thousands of SVG nodes. The final Figma map contains the Kabul highlight.
      out.hidden = false; out.style.zIndex = '2'; incoming.style.zIndex = '1';
      const map = out.querySelector('.map-art');
      motion(map, [{ transform:'translate(0,0) scale(1)' },{ transform:'translate(-1405px,-575px) scale(1.680471,1.791834)' }], {duration:850,easing:ease,fill:'forwards'});
      motion(out,[{opacity:1,offset:0},{opacity:1,offset:.68},{opacity:0,offset:1}],{duration:850,easing:'linear',fill:'forwards'});
      duration = 850;
    } else if (out && !reduced.matches) {
      out.hidden = false; out.style.zIndex = '1'; incoming.style.zIndex = '2';
      duration = incoming.id === 'sources' || index < old ? 400 : out.id === 'zoom' ? 600 : 550;
      motion(incoming, [{opacity:0},{opacity:1}], {duration,easing:ease,fill:'both'});
    }
    animateText(incoming, duration > 0 && incoming.id !== 'intro' ? Math.min(180,duration) : 0);
    if (duration) {
      // Generation guard also protects rapid key presses from stale timeouts.
      setTimeout(() => finishTransition(out,incoming,g),duration+35);
    } else finishTransition(out,incoming,g);
    preload(index + 1);
  }
  function forward() { show(Math.min(current + 1, slides.length-1)); }
  function backward() {
    // Back from Kabul skips the auto-advance map state, like the Figma prototype.
    show(current === ZOOM_INDEX+1 ? ZOOM_INDEX-1 : Math.max(current-1,0));
  }
  async function toggleFullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) await document.documentElement.requestFullscreen();
    } catch (e) { console.warn('Fullscreen is unavailable:',e); }
  }
  function controlsOn() {
    controls.classList.add('active'); clearTimeout(controlTimer);
    controlTimer=setTimeout(()=>controls.classList.remove('active'),2600);
  }
  function missing(img) {
    img.classList.add('missing');
    if (img.closest('.intro-mask')) document.querySelector('#intro').classList.add('use-fallback');
    if (!warningDismissed) warning.hidden=false;
  }
  // Browsers may not fetch images in hidden sections until used. Preload just the upcoming scene.
  function preload(index) {
    slides[index]?.querySelectorAll('img').forEach(img=> { if (!img.complete) { const p=new Image(); p.src=img.src; } });
  }
  stage.querySelectorAll('img').forEach(img=>{
    img.addEventListener('error',()=>missing(img));
    if (img.complete&&!img.naturalWidth) missing(img);
  });
  const regionProbe=new Image();
  regionProbe.onerror=()=>document.querySelector('.location-map').classList.add('no-mask');
  regionProbe.src='assets/location-mask.svg';
  back.onclick=backward; next.onclick=forward;
  document.querySelector('#fullscreen').onclick=toggleFullscreen;
  document.querySelector('#dismiss-warning').onclick=()=>{warningDismissed=true;warning.hidden=true;};
  window.addEventListener('resize',fit);
  document.addEventListener('fullscreenchange',fit);
  document.addEventListener('pointermove',controlsOn,{passive:true});
  document.addEventListener('keydown',e=>{
    if (e.ctrlKey||e.altKey||e.metaKey||e.repeat||e.target.closest('input,textarea,select,[contenteditable]')) return;
    if ([' ','Enter'].includes(e.key) && e.target.closest('button,a')) return;
    if (['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(e.key)) {e.preventDefault();forward();}
    else if (['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)) {e.preventDefault();backward();}
    else if (e.key.toLowerCase()==='f') {e.preventDefault();toggleFullscreen();}
    else if (e.key==='Home') {e.preventDefault();show(0,false,true);}
    else if (e.key==='End') {e.preventDefault();show(slides.length-1);}
    else if (e.key==='Escape') { controlsOn(); }
  });
  let startX = null;
  stage.addEventListener('touchstart',e=>{startX=e.changedTouches[0].clientX;},{passive:true});
  stage.addEventListener('touchend',e=>{if(startX===null)return;const dx=e.changedTouches[0].clientX-startX;startX=null;if(Math.abs(dx)>55){if(dx<0)forward();else backward();e.preventDefault();}},{passive:false});
  stage.addEventListener('click',e=>{if(!e.target.closest('a,button')) forward();});
  window.addEventListener('hashchange',()=>{const i=slides.findIndex(s=>'#'+s.id===location.hash);if(i>=0)show(i);});
  fit(); controlsOn(); const requested=slides.findIndex(s=>'#'+s.id===location.hash); show(requested<0?0:requested,true);
})();
