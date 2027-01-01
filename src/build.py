"""Builds index.html (Vietnamese) and en/index.html from page.template.html, everything inlined.

Run: python3 -I src/build.py PATH_TO_A_GOM_CHECKOUT  (needs `npm ci` done in its src/Gom.Web).
[[tiếng Việt||English]] in the template is the pair of words; %NAME% is filled from below.
"""
import base64, html, json, pathlib, re, subprocess, sys

src = pathlib.Path(__file__).resolve().parent
site, assets = src.parent, src / 'assets'
gom = pathlib.Path(sys.argv[1]).resolve()
www = gom / 'src/Gom.Web/wwwroot'
site_values = json.loads((src / 'site.json').read_text(encoding='utf-8'))
BASE = site_values['BASE']

def uri(path, mime):
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()

tiles = ['men', 'tiles', 'terrazzo', 'chanh', 'nonla', 'banhchung', 'drum', 'lotus', 'blossom', 'dao', 'lixi', 'rice']
stickers = ['1f602', '1f970', '1f60d', '1f44d', '1f389', '1f62d', '1f431', '1f35c']
qr = subprocess.run(['node', '--input-type=module', '-e', f"import {{ encodeQR }} from 'qr'; process.stdout.write(encodeQR('{BASE}', 'svg', {{ border: 1 }}));"],
                    cwd=gom / 'src/Gom.Web', capture_output=True, text=True, check=True).stdout
values = {
    'REGULAR': uri(assets / 'BeVietnamPro-Regular.woff2', 'font/woff2'),
    'SEMI': uri(assets / 'BeVietnamPro-SemiBold.woff2', 'font/woff2'),
    'BOLD': uri(assets / 'BeVietnamPro-Bold.woff2', 'font/woff2'),
    'GATE': uri(assets / 'gate.svg', 'image/svg+xml'),
    'PATTERNS': json.dumps({t: uri(www / f'patterns/{t}.svg', 'image/svg+xml') for t in tiles}),
    'STICKERS': json.dumps({s: uri(www / f'stickers/{s}.svg', 'image/svg+xml') for s in stickers}),
    'QR': qr, **site_values,
}

def fill(text):
    for name, value in values.items():
        text = text.replace('%' + name + '%', value)
    return text

template = (src / 'page.template.html').read_text(encoding='utf-8')
for n, (lang, out) in enumerate([('vi', 'index.html'), ('en', 'en/index.html')]):
    head, script = map(fill, template.split('<script>'))
    source = head[head.index('<body>'):]
    # The script keeps both languages, so that switching needs no reload; only the fixed page is written in one.
    script = script.replace('%LANG%', lang).replace('%SOURCE%', json.dumps(source).replace('</', '<\\/'))
    page = re.sub(r'\[\[((?:(?!\[\[).)*?)\|\|(.*?)\]\]', lambda m: m.group(n + 1), head, flags=re.S) + '<script>' + script
    (site / out).parent.mkdir(exist_ok=True)
    (site / out).write_text(page, encoding='utf-8')

# The setup page, in the landing page's look; its browser and iPhone steps are Gom's own setup guide, so the two cannot drift.
words = subprocess.run(['node', '--input-type=module', '-e', """
import { build } from 'esbuild';
const out = {};
for (const [code, name] of [['vi', 'vi'], ['en', 'en']]) {
  const { outputFiles } = await build({ entryPoints: [`Scripts/strings/${name}.ts`], bundle: true, format: 'esm', write: false });
  const words = (await import(`data:text/javascript;base64,${Buffer.from(outputFiles[0].contents).toString('base64')}`))[name];
  out[code] = { web: words.help.web.items, iphone: words.help.iphone };
}
process.stdout.write(JSON.stringify(out));
"""], cwd=gom / 'src/Gom.Web', capture_output=True, text=True, check=True).stdout
words = json.loads(words)
style = template[template.index('<style>') + len('<style>'):template.index('</style>')]
logo = re.search(r'fill-rule="evenodd" d="([^"]+)"', template).group(1)
setup = (src / 'setup.template.html').read_text(encoding='utf-8')
items = lambda rows: ''.join(f'<li>{html.escape(row, quote=False)}</li>' for row in rows)
for n, (lang, out) in enumerate([('vi', 'setup/index.html'), ('en', 'en/setup/index.html')]):
    page = re.sub(r'\[\[((?:(?!\[\[).)*?)\|\|(.*?)\]\]', lambda m: m.group(n + 1), setup, flags=re.S)
    values.update(STYLE=fill(style), LOGO=logo, WEB=items(words[lang]['web']), IPHONE=items(words[lang]['iphone']['items']),
                  IPHONE_HEADING=words[lang]['iphone']['heading'],
                  # Taken from a local Gom with made-up accounts.
                  SHOT_JOIN=uri(assets / f'setup/{lang}-join.png', 'image/png'), SHOT_NOTIFY=uri(assets / f'setup/{lang}-notify.png', 'image/png'))
    (site / out).parent.mkdir(parents=True, exist_ok=True)
    (site / out).write_text(fill(page), encoding='utf-8')
