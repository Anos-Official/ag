"""Patch the existing Afghanistan website's intro only. No downloads required."""
from pathlib import Path
import base64
import re
import shutil
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
MARK = '/* INTRO_FIX_V2 */'


def replace_once(source, old, new, label):
    if source.count(old) != 1:
        raise RuntimeError(f'Could not locate {label}. No files changed. This patch expects the original generated website.')
    return source.replace(old, new, 1)


def main():
    js_path, css_path = ROOT / 'presentation.js', ROOT / 'style.css'
    mask_path = ROOT / 'assets' / 'intro-mask.svg'
    for p in (js_path, css_path, mask_path, ROOT/'assets'/'intro-mountains.png', ROOT/'assets'/'intro-right.png'):
        if not p.is_file() or p.stat().st_size == 0:
            raise RuntimeError(f'Missing {p.relative_to(ROOT)}. Put this script in the website folder, with your downloaded assets.')
    js, css = js_path.read_text(encoding='utf-8'), css_path.read_text(encoding='utf-8')
    if MARK in js and MARK in css:
        print('The intro fix is already installed. Press Home to replay the intro.')
        return
    if MARK in js or MARK in css:
        raise RuntimeError('Only one file has been patched. Restore the original from the .before-intro-fix backup before retrying.')
    mask = mask_path.read_bytes()
    root = ET.fromstring(mask)
    if root.tag.split('}')[-1] != 'svg':
        raise RuntimeError('assets/intro-mask.svg is not a valid SVG file.')
    # Use the EXACT downloaded Figma mask, not a recreated silhouette.
    uri = 'data:image/svg+xml;base64,' + base64.b64encode(mask).decode('ascii')
    css = replace_once(css, "mask-image:url('assets/intro-mask.svg');", f'mask-image:url("{uri}");', 'intro mask CSS')
    css += f'\n{MARK}\n#intro.intro-preparing .intro-mask,#intro.intro-preparing .intro-fallback,#intro.intro-preparing .intro-right{{opacity:0!important}}\n'
    css += '.intro-mask{-webkit-mask-repeat:no-repeat;-webkit-mask-position:47.115px 156.62px;-webkit-mask-size:913.87px 839.62px;}\n'
    # Keep every existing slide, animation, and asset path unchanged.
    js = replace_once(js, '  function show(index, initial = false) {\n    if (!Number.isInteger(index) || index < 0 || index >= slides.length || index === current) return;', '''  /* INTRO_FIX_V2 */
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
    const source = maskCSS && maskCSS.match(/^url\\((["']?)(.*?)\\1\\)$/);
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
    if (!Number.isInteger(index) || index < 0 || index >= slides.length || (index === current && !replay)) return;''', 'show()')
    start = js.index("    if (initial && incoming.id === 'intro' && !reduced.matches) {")
    end = js.index("    } else if (out && out.id === 'map'", start)
    js = js[:start] + '''    if (incoming.id === 'intro') {
      playIntro(incoming,g);
      preload(index+1);
      return;
''' + js[end:]
    js = replace_once(js, "    for (const s of slides) { s.style.removeProperty('z-index'); s.hidden = true; }", "    for (const s of slides) { s.classList.remove('intro-preparing'); s.style.removeProperty('z-index'); s.hidden = true; }", 'transition cleanup')
    start = js.index('  const maskProbe=new Image();')
    end = js.index('  const regionProbe=new Image();', start)
    js = js[:start] + js[end:]
    js = replace_once(js, "else if (e.key==='Home') {e.preventDefault();show(0);}", "else if (e.key==='Home') {e.preventDefault();show(0,false,true);}", 'Home key replay')
    for path in (js_path, css_path):
        backup = path.with_name(path.name + '.before-intro-fix')
        if not backup.exists(): shutil.copy2(path, backup)
    js_path.write_text(js, encoding='utf-8')
    css_path.write_text(css, encoding='utf-8')
    print('Intro fixed. Original CSS and JS backed up.')
    print('Open index.html, then press Home to replay the opening. All other slides are unchanged.')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f'ERROR: {e}', file=sys.stderr)
        sys.exit(1)
