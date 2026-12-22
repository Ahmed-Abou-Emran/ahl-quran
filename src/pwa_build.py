# Build the installable app (GitHub Pages) from the artifact page in site/.  usage: python3 -I pwa_build.py <site dir> <repo dir>
import sys, os, shutil, hashlib, json
SITE, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT + '/data', exist_ok=True)
page = open(SITE + '/index.html', encoding='utf-8').read()
# fonts: the installed app carries its own copies (fonts/, fetched by fonts/fonts.css from Google Fonts' arabic + latin subsets),
# so they are cached with the app at install and work offline from the first open. The artifact page keeps the Google Fonts link.
import re
page, nlinks = re.subn(r'<link rel="(?:preconnect|stylesheet)" href="https://fonts\.(?:googleapis|gstatic)\.com[^"]*"[^>]*>\n?', '', page)
assert nlinks >= 1, 'Google Fonts link not found in the page'
FONTS = sorted(f for f in os.listdir(HERE + '/fonts') if f.endswith('.woff2'))
fontcss = open(HERE + '/fonts/fonts.css', encoding='utf-8').read()
preload = ''.join('<link rel="preload" href="fonts/%s" as="font" type="font/woff2" crossorigin>' % f for f in FONTS if f.endswith('-arabic.woff2') and ('400' in f or 'reem' in f))
head = '''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<!-- the page owns the safe areas: the top bar pads the notch, the bottom bars pad the home indicator -->
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#F7F2E8" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#171511" media="(prefers-color-scheme: dark)">
<meta name="description" content="كتب الأئمة في تعظيم القرآن، وورد التلاوة، والحفظ والمراجعة">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="favicon-32.png" sizes="32x32"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="أهل القرآن"><meta name="apple-mobile-web-app-status-bar-style" content="default">
<style>:root{color-scheme:light}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>
__FONTS__
</head><body>
'''
head = head.replace('__FONTS__', preload + '\n<style>\n' + fontcss + '</style>')
open(OUT + '/index.html', 'w', encoding='utf-8').write(head + page + '\n</body></html>\n')
hashes = {}
# data/ may hold folders (data/tafsir/<juz>.json): every file is copied and fingerprinted under its path from the site root
for root, dirs, files in os.walk(SITE + '/data'):
    dirs.sort()
    for f in sorted(files):
        if f.startswith('.'):
            continue
        rel = os.path.relpath(os.path.join(root, f), SITE).replace(os.sep, '/')
        os.makedirs(os.path.dirname(OUT + '/' + rel), exist_ok=True)
        shutil.copy(SITE + '/' + rel, OUT + '/' + rel)
        hashes[rel] = hashlib.sha1(open(SITE + '/' + rel, 'rb').read()).hexdigest()[:10]
# the tafsir files are fetched only when a topic's ayah is opened: past ~3 MB in all they are not stored at install
# but on first use (still under their fingerprint, so an update replaces exactly the changed ones)
LAZY_PREFIX = 'data/tafsir/'
lazy_size = sum(os.path.getsize(SITE + '/' + r) for r in hashes if r.startswith(LAZY_PREFIX))
lazy = sorted(r for r in hashes if r.startswith(LAZY_PREFIX)) if lazy_size > 3 * 1024 * 1024 else []
os.makedirs(OUT + '/fonts', exist_ok=True)
for f in FONTS:
    shutil.copy(HERE + '/fonts/' + f, OUT + '/fonts/' + f)
    hashes['fonts/' + f] = hashlib.sha1(open(HERE + '/fonts/' + f, 'rb').read()).hexdigest()[:10]
for f in ['icon-192.png', 'icon-512.png', 'apple-touch-icon.png', 'favicon-32.png']:
    shutil.copy(HERE + '/icons/' + f, OUT + '/' + f)
json.dump({"name": "أهل القرآن", "short_name": "أهل القرآن", "lang": "ar", "dir": "rtl", "start_url": "./#home", "scope": "./", "display": "standalone",
           "background_color": "#F7F2E8", "theme_color": "#2B2620", "description": "كتب الأئمة في تعظيم القرآن، وورد التلاوة، والحفظ والمراجعة",
           "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"}, {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"}, {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]},
          open(OUT + '/manifest.webmanifest', 'w'), ensure_ascii=False, indent=1)
ver = hashlib.sha1((open(OUT + '/index.html', 'rb').read()) + json.dumps(hashes).encode()).hexdigest()[:10]
sw = open(HERE + '/sw_template.js').read().replace('__VER__', ver).replace('__HASHES__', json.dumps(hashes)).replace('__LAZY__', json.dumps(lazy))
open(OUT + '/sw.js', 'w').write(sw)
# keep the build sources in the repo
os.makedirs(OUT + '/src/icons', exist_ok=True)
os.makedirs(OUT + '/src/fonts', exist_ok=True)
shutil.copy(HERE + '/fonts/fonts.css', OUT + '/src/fonts/fonts.css')
for f in ['parse.py', 'check.mjs', 'pwa_build.py', 'sw_template.js']:
    shutil.copy(HERE + '/' + f, OUT + '/src/' + f)
shutil.copy(SITE + '/index.html', OUT + '/src/page.html')
for f in os.listdir(HERE + '/icons'): shutil.copy(HERE + '/icons/' + f, OUT + '/src/icons/' + f)
print('built', OUT, 'version', ver, '·', len(hashes), 'fingerprinted files ·', len(lazy), 'cached on first use (%.1f MB of tafsir)' % (lazy_size / 1048576))
