"""Publish a Claude Design export of the Winter Challenge page as the site's static page.

Usage (from the repo root):
    python3 scripts/winter-challenge-from-design.py "path/to/Winter Build Challenge FINAL.html"

Writes winter-challenge/index.html and public/winter-challenge/{img,fonts}/.
The export is one HTML file that unpacks itself in the browser: a JSON template
plus a manifest of base64 assets. This script unpacks it ahead of time, gives the
files readable names, restores SVG attributes the design runtime would restore,
and replaces the runtime's countdown bindings with a small script.
"""
import base64, gzip, json, os, re, shutil, sys, tempfile, html


def unpack(bundle_path):
    t = open(bundle_path, encoding='utf-8').read()

    def block(kind):
        m = re.search(r'<script type="__bundler/' + kind + r'">\s*(.*?)\s*</script>\s*(?=<script type="__bundler|</body>)', t, re.S)
        if not m:
            sys.exit(f'Not a Claude Design export: missing __bundler/{kind}')
        return m.group(1)

    out = tempfile.mkdtemp(prefix='wc-design-')
    os.makedirs(os.path.join(out, 'assets'))
    open(os.path.join(out, 'template.html'), 'w', encoding='utf-8').write(json.loads(block('template')))
    exts = {'image/png': '.png', 'image/jpeg': '.jpg', 'image/svg+xml': '.svg', 'image/webp': '.webp', 'font/woff2': '.woff2',
            'text/javascript': '.js', 'application/javascript': '.js', 'text/css': '.css'}
    for uuid, entry in json.loads(block('manifest')).items():
        data = base64.b64decode(entry['data'])
        if entry.get('compressed'):
            data = gzip.decompress(data)
        open(os.path.join(out, 'assets', uuid + exts.get(entry['mime'], '.bin')), 'wb').write(data)
    return out


if len(sys.argv) != 2:
    sys.exit(__doc__)
src, repo = unpack(sys.argv[1]), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = open(os.path.join(src, 'template.html'), encoding='utf-8').read()
assets = {f.split('.')[0]: f for f in os.listdir(os.path.join(src, 'assets'))}

def slug(s):
    s = s.lower().replace('&', 'and')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

# Readable names for the files the page uses. The export gives every asset a new
# random id each time, so names come from what the asset is, never from its id.
UU = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
names = {}

# Fonts: family, weight and style from their @font-face rule.
for block in re.findall(r'@font-face\s*\{([^}]*)\}', t):
    m = re.search(r'url\("?(' + UU.pattern + r')"?\)', block)
    if not m:
        continue
    fam = re.search(r"font-family:\s*'([^']+)'", block).group(1)
    weight = (re.search(r'font-weight:\s*(\d+)', block) or re.search(r'()', '')).group(1) or '400'
    italic = '-italic' if re.search(r'font-style:\s*italic', block) else ''
    subset = '-latin' if 'unicode-range' in block else ''
    names.setdefault(m.group(1), f'fonts/{slug(fam)}-{weight}{italic}{subset}')

def img_tags(chunk):
    """Yield (uuid, alt, text right after the tag) for every <img> whose src is an asset."""
    for m in re.finditer(r'<img\b[^>]*>', chunk):
        tag = m.group(0)
        src = re.search(r'\ssrc="(' + UU.pattern + r')"', tag)
        if src:
            alt = re.search(r'\salt="([^"]*)"', tag)
            yield src.group(1), (alt.group(1).strip() if alt else ''), chunk[m.end():m.end() + 300]

# Header logos: Superteam Vietnam first, Solana second.
brand = re.search(r'class="(?:wbc|rto)-brand".*?</a>', t, re.S)
if brand:
    for (uuid, _, _), name in zip(img_tags(brand.group(0)), ('img/superteamvn-logo', 'img/solana-logo')):
        names.setdefault(uuid, name)

# The race car rides the road; alts longer than a few words are cut to five.
car = re.search(r'<img class="rto-car" src="(' + UU.pattern + ')"', t)
if car:
    names.setdefault(car.group(1), 'img/race-car')

SPECIAL = {'winter': 'img/winter-title', 'challenge': 'img/challenge-title', 'solana': 'img/solana-logo'}
for uuid, alt, after in img_tags(t):
    if alt.lower().startswith('snow globe'):
        names.setdefault(uuid, 'img/snow-globe')
    elif alt:
        names.setdefault(uuid, SPECIAL.get(slug(alt), 'img/' + '-'.join(slug(alt).split('-')[:5])))
for uuid, alt, after in img_tags(t):
    # An icon next to a name ("FluxRPC", "RugCheck") takes that name.
    label = re.match(r'\s*<span[^>]*>([^<]{2,40})</span>', after)
    if not alt and label:
        names.setdefault(uuid, 'img/' + slug(label.group(1)))
for uuid, alt, after in img_tags(t):
    # A card icon takes the card's first line of text ("Rookie seat" → icon-rookie-seat).
    words = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', after))).strip().split(' ')[:3]
    if not alt and words and words[0]:
        names.setdefault(uuid, 'img/icon-' + slug(' '.join(words)))
for uuid, _, _ in img_tags(t):
    names.setdefault(uuid, 'img/asset-' + uuid[:8])
# Backgrounds set in CSS (url("…")): the hero's is the first in the #top section.
top = re.search(r'<section id="top"[^>]*>', t)
if top:
    m = UU.search(top.group(0))
    if m and m.group(0) in assets:
        names.setdefault(m.group(0), 'img/hero-background')
for uuid in UU.findall(t):
    if uuid in assets and not assets[uuid].endswith(('.js', '.css')):
        names.setdefault(uuid, 'img/background-' + uuid[:8])

taken = {}
for uuid, name in sorted(names.items()):
    if name in taken.values():
        names[uuid] = name + '-' + uuid[:4]
    taken[uuid] = names[uuid]

pub = os.path.join(repo, 'public', 'winter-challenge')
for sub in ('img', 'fonts'):
    shutil.rmtree(os.path.join(pub, sub), ignore_errors=True)
    os.makedirs(os.path.join(pub, sub))

def url_for(u):
    f = assets[u]
    rel = names[u] + os.path.splitext(f)[1]
    shutil.copyfile(os.path.join(src, 'assets', f), os.path.join(pub, rel))
    return '/winter-challenge/' + rel

# Split the export: <helmet> holds head material, the page is the div after it.
head_part = re.search(r'<helmet>(.*?)</helmet>', t, re.S).group(1)
body_part = re.search(r'</helmet>(.*?)</x-dc>', t, re.S).group(1)
title = html.unescape(re.search(r'<title>(.*?)</title>', t).group(1))
title = re.sub(r'\s*\([^)]*\)\s*$', '', title)  # drop a design-variant label like "(snow road)"

def swap(s):
    return UU.sub(lambda m: url_for(m.group(0)) if m.group(0) in names else m.group(0), s)
head_part, body_part = swap(head_part), swap(body_part)

# The design's own component script runs in the design tool's runtime; the page
# script below does the same work (countdown, starting lights, road, lap HUD).
body_part = re.sub(r'<script type="text/x-dc".*?</script>', '', body_part, flags=re.S)

# Template values the design runtime filled in.
body_part = body_part.replace('{{countLabel}}', '<span data-count="label">Lights out in</span>')
body_part = body_part.replace('aria-label="{{countAria}}"', 'data-count="timer" aria-label="Lights out in"')
for k in ('days', 'hours', 'minutes', 'seconds'):
    body_part = body_part.replace('{{%s}}' % k, '<span data-count="%s">00</span>' % k)
body_part = re.sub(r'class="([^"]*?)\s*\{\{lightsClass\}\}"', r'class="\1" data-lights', body_part)
body_part = body_part.replace('{{lapNum}}', '<span data-lap-num>01</span>')
body_part = body_part.replace('{{lapName}}', '<span data-lap-label>Starting grid</span>')
body_part = re.sub(r' data-canvas-(width|height)="\d+"', '', body_part)
# The design tool stores camelCase SVG attributes as sc-camel-<kebab>; its runtime restores them.
def camel(m):
    parts = m.group(1).split('-')
    return parts[0] + ''.join(w.capitalize() for w in parts[1:]) + '='
body_part = re.sub(r'sc-camel-([a-z-]+)=', camel, body_part)
head_part = re.sub(r'sc-camel-([a-z-]+)=', camel, head_part)
assert '{{' not in body_part and 'sc-camel' not in body_part and not UU.search(body_part + head_part), 'unresolved template data'

# Meta description: the first full sentence paragraph of the hero section.
def text_of(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()
hero = re.search(r'<section id="top".*?</section>', body_part, re.S).group(0)
intro = next(x for x in (text_of(p) for p in re.findall(r'<p\b[^>]*>(.*?)</p>', hero, re.S)) if len(x) > 80)


PAGE_JS = r"""
      // What the design's component did in the design tool, as a plain script:
      // countdown and starting lights, the road drawn around the content with the
      // car following the scroll, and the lap HUD. Times are in Vietnam (UTC+7).
      ;(function () {
        var kickoff = Date.parse('2026-12-01T00:00:00+07:00')
        var demo = Date.parse('2027-01-16T00:00:00+07:00')
        var doc = document
        var q = function (s) { return doc.querySelector(s) }
        var pad = function (n) { return String(n).padStart(2, '0') }

        function tick() {
          var now = Date.now(), target = kickoff, label = 'Lights out in'
          if (now >= kickoff) { target = demo; label = 'Time left until Demo Day' }
          var diff = Math.max(0, target - now)
          if (now >= demo) { label = 'Demo Day is done. See you next season.'; diff = 0 }
          var d = Math.floor(diff / 86400000), h = Math.floor(diff / 3600000) % 24
          var m = Math.floor(diff / 60000) % 60, s = Math.floor(diff / 1000) % 60
          var set = function (k, v) { var el = q('[data-count="' + k + '"]'); if (el) el.textContent = v }
          set('label', label); set('days', pad(d)); set('hours', pad(h)); set('minutes', pad(m)); set('seconds', pad(s))
          var timer = q('[data-count="timer"]')
          if (timer) timer.setAttribute('aria-label', label + ': ' + d + ' days, ' + h + ' hours, ' + m + ' minutes')
          var lights = q('[data-lights]')
          if (lights) lights.classList.toggle('is-out', now >= kickoff)
        }
        tick()
        setInterval(tick, 1000)

        var lut = null, roadKey = '', frames = 0, lapShown = 0

        function buildRoad(course, svg, W, H) {
          var cr = course.getBoundingClientRect()
          var zones = []
          var opaque = 'ul,ol,figure,.rto-card,.rto-prize,.wbc-marquee,.rto-flag,.rto-car,svg,img'
          function push(b) { if (b.width > 1 && b.height > 1) zones.push({ t: b.top - cr.top, b: b.bottom - cr.top, r: b.right - cr.left }) }
          function walk(el) {
            if (el.matches(opaque)) return
            if (getComputedStyle(el).display === 'none') return
            if (el.tagName === 'A' || el.classList.contains('rto-btn')) { push(el.getBoundingClientRect()); return }
            var hasText = Array.prototype.some.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim() })
            if (hasText || !el.children.length) {
              var r = doc.createRange(); r.selectNodeContents(el)
              Array.prototype.forEach.call(r.getClientRects(), push)
              return
            }
            Array.prototype.forEach.call(el.children, walk)
          }
          course.querySelectorAll('.rto-sec').forEach(function (sec) { Array.prototype.forEach.call(sec.children, walk) })
          var asph = svg.querySelector('.rto-r3')
          var half = parseFloat(getComputedStyle(asph).strokeWidth) / 2 + 18
          var xmax = W - half - 8, off = W + half * 0.3
          var step = 10, N = Math.ceil(H / step) + 1, k, qq
          var need = new Float32Array(N)
          zones.forEach(function (z) {
            var x = z.r + 36 + half
            if (x > xmax) x = off
            var a = Math.max(0, Math.floor((z.t - 40) / step)), b = Math.min(N - 1, Math.ceil((z.b + 40) / step))
            for (var i = a; i <= b; i++) if (x > need[i]) need[i] = x
          })
          var R = Math.max(10, Math.round(Math.min(280, Math.max(180, W * 0.22)) / step))
          var dil = new Float32Array(N)
          for (k = 0; k < N; k++) { var mx = 0; for (qq = Math.max(0, k - 2 * R); qq <= Math.min(N - 1, k + 2 * R); qq++) if (need[qq] > mx) mx = need[qq]; dil[k] = mx }
          function box(src, r) { var out = new Float32Array(N); for (var i = 0; i < N; i++) { var sum = 0, c = 0; for (var j = i - r; j <= i + r; j++) { sum += src[Math.min(N - 1, Math.max(0, j))]; c++ } out[i] = sum / c } return out }
          var env = box(box(dil, R), R)
          var period = Math.min(1300, Math.max(800, W * 0.8)), amp = Math.min(W * 0.17, 240)
          var mix = new Float32Array(N)
          for (k = 0; k < N; k++) { var sw = Math.sin(k * step / period * Math.PI * 2 + 1.2); mix[k] = Math.max(env[k] + amp * (0.5 + 0.5 * sw), W * 0.5 + amp * sw) }
          var r2 = Math.max(4, Math.round(R / 2))
          var sm = box(box(mix, r2), r2)
          var k1 = N - 1
          while (k1 > 0 && need[k1] <= W * 0.5) k1--
          var e1 = Math.max(4, Math.min(2 * R, N - 1 - k1))
          var flag = course.querySelector('.rto-flag')
          if (flag) flag.style.left = Math.min(sm[0], W - 80).toFixed(1) + 'px'
          for (k = 0; k <= e1; k++) { var t = k / e1, e = t * t * (3 - 2 * t), kk = N - 1 - k; sm[kk] = W / 2 + (sm[kk] - W / 2) * e }
          for (k = 0; k < N; k++) sm[k] = Math.max(sm[k], need[k])
          var gap = Math.max(6, Math.round(R / 3))
          var P = []
          for (k = 0; k < N; k += (k > N - 1 - e1) ? Math.max(3, Math.round(gap / 2)) : gap) P.push([sm[k], Math.min(k * step, H)])
          if (P[P.length - 1][1] < H) P.push([W / 2, H])
          var f = function (v) { return v.toFixed(1) }
          var d = 'M' + f(P[0][0]) + ' ' + f(P[0][1])
          for (var i = 0; i < P.length - 1; i++) {
            var p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)]
            var c1x = p1[0] + (p2[0] - p0[0]) / 6, c1y = p1[1] + (p2[1] - p0[1]) / 6
            var c2x = p2[0] - (p3[0] - p1[0]) / 6, c2y = p2[1] - (p3[1] - p1[1]) / 6
            c1y = Math.min(Math.max(c1y, p1[1]), p2[1]); c2y = Math.min(Math.max(c2y, p1[1]), p2[1])
            d += ' C' + f(c1x) + ' ' + f(c1y) + ' ' + f(c2x) + ' ' + f(c2y) + ' ' + f(p2[0]) + ' ' + f(p2[1])
          }
          svg.setAttribute('viewBox', '0 0 ' + W.toFixed(1) + ' ' + H.toFixed(1))
          svg.querySelectorAll('path').forEach(function (p) { p.setAttribute('d', d) })
          var mr = svg.querySelector('mask'), rect = mr && mr.querySelector('rect')
          if (mr && rect) {
            [mr, rect].forEach(function (el) { el.setAttribute('x', -200); el.setAttribute('y', 0); el.setAttribute('width', W + 400); el.setAttribute('height', H) })
          }
          var total = asph.getTotalLength(), n = 900
          lut = []
          for (i = 0; i <= n; i++) { var pt = asph.getPointAtLength(total * i / n); lut.push([pt.x, pt.y]) }
        }

        function frame() {
          var course = q('.rto-course'), car = q('.rto-car'), svg = q('.rto-road')
          var vh = window.innerHeight || doc.documentElement.clientHeight
          if (course && car && svg) {
            var r = course.getBoundingClientRect(), W = r.width, H = r.height
            frames++
            var key = Math.round(W) + 'x' + Math.round(H)
            if (W > 0 && H > 0 && (key !== roadKey || frames % 120 === 0)) { roadKey = key; buildRoad(course, svg, W, H) }
            if (lut && W > 0 && H > 0) {
              var target = Math.min(Math.max(vh * 0.42 - r.top, 0), H)
              var lo = 0, hi = lut.length - 1
              while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (lut[mid][1] < target) lo = mid; else hi = mid }
              var a = lut[lo], b = lut[hi]
              var t = b[1] === a[1] ? 0 : (target - a[1]) / (b[1] - a[1])
              var x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t
              var i0 = Math.max(0, lo - 3), i1 = Math.min(lut.length - 1, hi + 3)
              var ang = Math.atan2(lut[i1][1] - lut[i0][1], lut[i1][0] - lut[i0][0]) * 180 / Math.PI
              car.style.transform = 'translate(' + (x - car.offsetWidth / 2).toFixed(1) + 'px,' + (y - car.offsetHeight / 2).toFixed(1) + 'px) rotate(' + ang.toFixed(1) + 'deg)'
              car.style.opacity = '1'
            }
          }
          var lap = 1, name = 'Starting grid'
          doc.querySelectorAll('[data-lap]').forEach(function (sec) {
            if (sec.getBoundingClientRect().top <= vh * 0.45) { lap = +sec.getAttribute('data-lap'); name = sec.getAttribute('data-lap-name') }
          })
          if (lap !== lapShown) {
            lapShown = lap
            var num = q('[data-lap-num]'), label = q('[data-lap-label]')
            if (num) num.textContent = pad(lap)
            if (label) label.textContent = name
          }
          var fill = q('.rto-hud-fill')
          if (fill) {
            var se = doc.scrollingElement || doc.documentElement
            var max = Math.max(1, se.scrollHeight - vh)
            fill.style.transform = 'scaleX(' + Math.min(1, Math.max(0, (window.scrollY || se.scrollTop || 0) / max)).toFixed(4) + ')'
          }
        }
        function loop() { try { frame() } catch (e) {} requestAnimationFrame(loop) }
        requestAnimationFrame(loop)
      })()
""".strip('\n')

page = f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(intro)}" />
    <meta name="theme-color" content="#0b4a94" />
    <link rel="icon" href="/favicon.ico?v=2" sizes="any" />
    <link rel="icon" href="/favicon.svg?v=2" type="image/svg+xml" />
    <link rel="apple-touch-icon" href="/apple-touch-icon.png?v=2" />
    <link rel="canonical" href="https://vn.superteam.fun/winter-challenge/" />
    <meta property="og:type" content="website" />
    <meta property="og:site_name" content="Superteam Vietnam" />
    <meta property="og:title" content="Build Station: Winter Challenge" />
    <meta property="og:description" content="{html.escape(intro)}" />
    <meta property="og:url" content="https://vn.superteam.fun/winter-challenge/" />
    <meta property="og:image" content="https://vn.superteam.fun/winter-challenge/poster-1200.jpg" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:image" content="https://vn.superteam.fun/winter-challenge/poster-1200.jpg" />
    <link rel="preload" as="image" href="/winter-challenge/img/winter-title.webp" />
    <link rel="preload" as="image" href="/winter-challenge/img/challenge-title.webp" />
    <!-- Design by the Superteam Vietnam team (Claude Design export), converted to a static page. -->
{head_part}
  </head>
  <body>
{body_part.strip()}
    <script>
{PAGE_JS}
    </script>
  </body>
</html>
'''
open(os.path.join(repo, 'winter-challenge', 'index.html'), 'w', encoding='utf-8').write(page)
used = sorted(set(names[u] for u in names if u in t))
print('files:', len(used)); print('title:', title); print('description:', intro)
