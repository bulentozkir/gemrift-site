# Gemrift

A responsive, dependency-free showcase for Gemrift, featuring authentic in-game
character captures, real gameplay screenshots, and a locally hosted gameplay video.
The site is laid out like a cave survey, with X-braced steel markers, a
slate-and-copper palette, and gold reserved for key actions. An in-game close-up
leads the page; the gameplay section shows the full HUD and mini map. The
redesign follows [Unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky
(CC BY 4.0).

## Current game experience

- The 18-second Hasty Allotment Plaza trailer is Windows gameplay with sound.
  Screenshots, the Milo pose strip, and the mini-map/HUD close-up are authentic
  captures from the current Godot 4.7.2 .NET build.
- The opening title screen provides a top-left 30-language selector, a 5-gem
  difficulty slider, and a *"Show me the game play"* demo alongside *Start game*.
- Junior is the default of five difficulty levels (`Junior`, `Senior`,
  `Principal`, `Expert`, `Distinguished`). Difficulty does not change cave
  layouts or enemy populations; at `Junior` and `Senior` the exit opens at the
  cave's gem quota, while from `Principal` up the exit requires every collectible
  gem in the cave (`diamondsRequiredMax`).
- The clock is relaxed by default: zero removes the remaining-time bonus, not
  the attempt. Strict clock is optional. Meeting the gem goal drops a green
  *Quota met* notice at the top of the cave view; fresh cave entries reveal
  cell-by-cell over two seconds while retries start immediately.
- Hold V to scout with play and the clock paused. The full-cave mini map can be
  hidden with Ctrl+X and restored with Ctrl+Z.
- Settings is organized into four tabs (`Game`, `Sound`, `Graphics`, `Controls`)
  with high contrast, reduced motion, grid-line intensity (`G`), miner cell box
  (`B`), sound captions, volume, and remappable controls and menu shortcuts.
  Attempts are unlimited; the death banner names the retry key.
- Live room resolutions (*"Show me resolution"* bulb) play verified step-by-step
  JSON replays directly on the cave board completely offline across all 215 caves
  and all five difficulties—with pause/resume, `1×`/`2×`/`4×`/`8×` speed, replay,
  and Esc close (no external MP4 downloads or video cache). Caves 1–20 are free
  immediately; from cave 21 onward, 19 failures on a cave unlock that cave's
  resolution for everyone on every platform, while an active full Microsoft Store
  license and 2 failures on one cave unlock resolutions across the entire campaign.
- Windows releases ship native `x64` and `ARM64` packages in the Microsoft Store
  bundle, with single-instance window activation.

Gameplay and accessibility explanations reuse the game's localized Help in all
30 site languages. Recheck these against the game when its behavior changes.
The bestiary describes the current campaign, not unsupported biome promises.

## Preview locally

Build and serve the same static files GitHub Pages publishes. The build needs
only Python 3.9+ and its standard library:

```powershell
python scripts\build.py
python -m http.server --bind 127.0.0.1 --directory _site 8080
```

Visit http://localhost:8080 or try http://localhost:8080/de/. Run
`python -m unittest discover -s scripts` to verify the published pages and sitemap.

## Publish on GitHub Pages

1. Push the site to the `website` branch of `bulentozkir/gemrift-site`
   (the workflow also supports `main`).
2. In the repository's **Settings > Pages**, select **GitHub Actions** as the source.
3. Run the **Deploy Gemrift to GitHub Pages** workflow, or push a new commit.
4. The public site will be at https://bulentozkir.github.io/gemrift-site/.

The workflow builds published HTML (including `404.html`), CSS, JavaScript,
the web app manifest, search metadata, and local media into `_site/`.
Earlier external MP4 solution recordings
were retired when Gemrift switched to bundled, offline in-engine JSON resolution
playback. The optimized gameplay clip and authentic captures are included in
`assets`.

## Search and sharing

- **Multilingual indexing:** The build renders all five pages in 30 languages,
  including titles, descriptions, content, and structured data. Each page has
  a self-referencing canonical and reciprocal `hreflang` links in both `<head>`
  and `sitemap.xml` (`xhtml:link`). English keeps the existing URLs; other
  languages use directories such as `/de/` and `/pt-br/`. Legacy `?lang=de`
  links forward in the browser to the new URL.
- **GDash heritage & structured data:** `index.html` and [copyright.html](./copyright.html)
  document Gemrift's 215 classic cave layouts preserved from the MIT-licensed
  [GDash collection](https://github.com/meonwax/gdash) (fork of Czirkos Zoltan's
  [GDash](https://bitbucket.org/czirkoszoltan/gdash)) and its Boulder Dash /
  Emerald Mine cave-mining physics tradition. Localized Schema.org JSON-LD
  publishes `WebSite`, `WebPage`, `VideoGame` / `SoftwareApplication` (including
  `isBasedOn` for GDash and Godot Engine, localized `keywords`, `featureList`,
  and `character`), and `FAQPage` matching the expandable field-guide entries.
- **Video and images:** The trailer has a [watch page](./gameplay.html) with a
  visible native player and `VideoObject` structured data. The generated
  sitemap lists canonical pages, reciprocal `hreflang` alternates, gameplay
  images, and the trailer watch URLs. The 404 page is not indexed and is not in
  the sitemap.
- **After publishing:** Submit the
  [sitemap](https://bulentozkir.github.io/gemrift-site/sitemap.xml) in Google
  Search Console. Inspect the homepage, a translated URL, and the trailer
  watch page to confirm how Google crawls them.

Edit the root HTML templates, `languages.json`, and the `i18n` catalogs rather
than `_site/`. If the public URL changes, update `SITE_URL` in
[the build script](./scripts/build.py), `robots.txt`, and the public URLs in
the root HTML templates.

## Content and accessibility

- Milo’s portrait and the bestiary plates are illustrations. The in-game
  sprite, pose sheet, cave screenshots, and clip show the actual Windows game.
- Milo’s cave cutaway is still until you choose a move or select **Play all**.
  Playback stops drawing when the canvas is off-screen or the tab is hidden.
  With reduced motion enabled, the manual controls show static poses instead.
- Download and trial links use the same official [Microsoft Store listing](https://apps.microsoft.com/detail/9p3qhcnq5sl3?hl=en-US&gl=US) in every language.
- The video dialog supports keyboard dismissal and native playback controls.
- The site is translated into the same 30 languages as the game. Strings live in
  `i18n/<code>.json` (keys from `i18n/en.json`), languages in `languages.json`, and
  pages use `data-i18n` attributes. Pick a language in the header or share
  its localized URL directly.
- On phones and tablets, use the header menu to reach all sections. The
  language and theme controls remain available with the menu closed.
- The game-matched dark cave theme is the default; a light stone-and-copper
  theme is available in the header.
  For a fixed preview, append `?scoutTheme=light` or `?scoutTheme=dark`.
- All imagery and media are local; the site uses no analytics, trackers, external
  font services, or third-party runtime dependencies.