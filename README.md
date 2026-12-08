# Afghanistan — physical geography

A direct, vanilla HTML/CSS/JavaScript implementation of the existing 1920 × 1080 Figma presentation. No Node, npm, build step, Anima subscription, GSAP CDN or web server is required for playback. The browser uses native Web Animations, which avoids interpolating the thousands of original map vectors.

## First run (required)

1. Extract the entire ZIP to a folder on your laptop.
2. Run `setup-assets.bat` on Windows (requires Python 3; you can instead run `python setup_assets.py` from the extracted directory). On other operating systems run `python3 setup_assets.py`.
3. Open `index.html` in Chrome or Edge. The setup script downloads the Figma source images and masks using the asset URLs listed in `asset-manifest.json`. It also attempts to download the two original Google Fonts families and their licenses. After a successful setup, images and fonts are local and the website can run offline. It does not load temporary Figma asset URLs during playback.

**Important:** the Figma asset host was unreachable from the environment that generated this project. The ZIP includes the Kabul photograph you uploaded, but the 18 remaining source image/mask assets are not bundled. The one-time setup step is required; its downloads have not been tested on your laptop. Figma's generated asset URLs are temporary (documented as expiring after seven days). Run setup promptly. If a download fails, the script reports the asset name and the Figma node ID. Use the actual original image or SVG mask from that node, save it with the exact filename under `assets/`, then rerun the script. The `asset-manifest.json` records the exact source for every asset. The intro mask and location mask are separate SVGs; if unavailable the code has text/no-mask fallbacks. For the other images, missing files are deliberately not replaced with unrelated photos.

## Presenting

- Right arrow, Space, Enter, Page Down or click the slide: next.
- Left arrow or Page Up: previous. Going backward from Kabul skips the automatic zoom stage.
- F: fullscreen. Home/End: first/last scene. Moving the pointer reveals the navigation controls; they fade when idle. Touch users can swipe.
- Intro plays once; text entrances play once per slide visit and remain visible. The Kabul zoom uses a single image transformation and a short crossfade to the final map, holds for four seconds, then proceeds to the city. Press Right to skip the hold. Reduced-motion preferences are respected.
- Bookmark a scene using its URL hash (e.g. `#climate`).

## Project files

- `index.html`: all 13 logical scenes, original editable slide text, Figma node IDs, layer positions and captions. The initial blank intro and the duplicate Figma entrance states are represented by JavaScript rather than additional slides.
- `style.css`: stage scaling, original typography, gradients, masks, controls.
- `presentation.js`: navigation, one-shot animations, map zoom, fullscreen.
- `asset-manifest.json`: exact original Figma asset URLs, filenames and originating node IDs, plus optional public font downloads.
- `setup_assets.py` and `setup-assets.bat`: one-time local setup.
- `assets/`: actual local images and fonts after running setup.

The rendered slide composition was transcribed from the latest Figma design context. The supplied Kabul image is 2048 × 1536, placed using the Figma image layer's 3264 × 2448 virtual geometry. The same source is preserved. The location slide contains only the visible map region of the imported Britannica document; off-canvas article header/footer layers and the heavy archived vector maps are not carried into the website.

## GitHub Pages

After **successfully downloading every image asset**, create a repository, upload all the files and the populated `assets/` folder to its root, then enable Settings > Pages > Deploy from a branch > main > / (root). Do not publish `asset-manifest.json` with its temporary asset URLs: it is only needed for the one-time setup. You can also omit the downloader scripts after local setup. Keep the photo credits and font licenses. The website's original citation slide is unchanged; photo credits are in `PHOTO-CREDITS.md`.

## Known verification limits

The code was syntax-checked and the slide/asset references were checked statically. The execution environment blocks local browser navigation, so live playback could not be tested here. Visual matching of the complete deck requires the Figma asset setup to succeed. The local copy of the user's Kabul image is the only photo available in this environment. The browser's fallback fonts are not a substitute for the original fonts; setup attempts to fetch them. Check the full deck at your projector resolution after setup.
