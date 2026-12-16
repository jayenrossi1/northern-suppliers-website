"""Builds one small static page per product (p/<product id>.html) plus sitemap.xml, so search engines can list each item.
Uses only public catalogue fields: name, pack, brand, category, type, SKU, product ID, photo. Run: python3 _tools/pages.py"""
import os, json, html, datetime, urllib.parse, collections, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://northernsuppliers.net.au/'
CSS = '''@font-face{font-family:"NSAmp";src:local("Arial"),local("Helvetica Neue"),local("Helvetica"),local("Roboto"),local("Liberation Sans");unicode-range:U+26}
@font-face{font-family:"Archivo";src:url(../fonts/archivo-var.woff2) format("woff2");font-weight:100 900;font-display:swap}
*{box-sizing:border-box}body{margin:0;background:#081b42;color:#f4f8ff;font:17px/1.6 "NSAmp","Archivo","Segoe UI",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:#ffcb5c}.w{max-width:1080px;margin:0 auto;padding:0 clamp(18px,4vw,44px)}
header{background:#071735;border-bottom:1px solid rgba(255,255,255,.1)}header .w{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:68px}
.brand{display:flex;align-items:center;gap:.7rem;color:#fff;text-decoration:none;font-weight:700;font-size:1.1rem}.brand img{border-radius:50%}
.all{font-weight:600;text-decoration:none;min-height:44px;display:inline-flex;align-items:center}
main{padding:clamp(1.5rem,4vw,3rem) 0}.card{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);background:#1a4a9e;border-radius:16px;overflow:hidden}
.ph{background:#fff;display:grid;place-items:center;min-height:280px}.ph img{width:100%;height:auto;display:block}.ph span{color:#51607f;padding:2rem;text-align:center}
.t{padding:clamp(1.3rem,3vw,2.4rem);display:grid;gap:.9rem;align-content:start}.cat{margin:0;font-weight:600}.cat a{text-decoration:none}
h1{margin:0;font-size:clamp(1.6rem,3.4vw,2.2rem);line-height:1.1;letter-spacing:-.02em}.d{margin:0;font-size:1.1rem;color:#cbd8f3}
.pk{margin:0}.pk a{font-weight:600}
dl{margin:0;display:grid;grid-template-columns:auto minmax(0,1fr);border-top:1px solid #3a66b8}dt,dd{margin:0;padding:.6rem 0;border-bottom:1px solid #3a66b8}dt{color:#cbd8f3;padding-right:1.5rem}dd{font-weight:600;overflow-wrap:anywhere}
.go{justify-self:start;background:#f0a81a;color:#1b1300;font-weight:600;text-decoration:none;padding:.95rem 1.6rem;border-radius:10px;min-height:54px;display:inline-flex;align-items:center}.go:hover{background:#ffd166}
.f{margin:0;color:#cbd8f3;font-size:.95rem}.s{margin:0;display:grid;gap:.1rem}.s a{color:#fff;font-weight:600;text-decoration:none}
footer{padding:1.5rem 0 2.5rem;color:#cbd8f3;font-size:.95rem}
:focus-visible{outline:3px solid #f0a81a;outline-offset:3px;border-radius:6px}
@media (max-width:760px){.card{grid-template-columns:minmax(0,1fr)}}
'''
def e(t): return html.escape(str(t), quote=True)
def build(P=None):
    if P is None:
        s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        i = s.find('var PRODUCTS=') + len('var PRODUCTS='); j = s.find('];', i) + 1
        P = json.loads(s[i:j])
    out = os.path.join(ROOT, 'p'); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'p.css'), 'w', encoding='utf-8').write(CSS)
    groups = collections.defaultdict(list)
    for p in P: groups[(p['name'], p.get('brand', ''), p['type'])].append(p)
    keep = set(); today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)).strftime('%Y-%m-%d')
    for p in P:
        pid = p.get('pid')
        if not pid: continue
        name, desc, brand, cat, typ = p['name'], p.get('desc', ''), p.get('brand', ''), p['cat'], p['type']
        sib = [x for x in groups[(name, brand, typ)] if x is not p and x.get('pid')]
        if len({x.get('desc') for x in sib} | {desc}) != len(sib) + 1: sib = []
        url = f'{SITE}p/{pid}.html'; img = f'{SITE}img/{pid}.webp' if p.get('img') else ''
        ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': name, 'description': f'{name}, {desc}' if desc else name,
              'sku': p['sku'], 'productID': str(pid), 'category': f'{cat} > {typ}', 'url': url}
        if brand: ld['brand'] = {'@type': 'Brand', 'name': brand}
        if img: ld['image'] = img
        page = f'''<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(name)} | Northern Suppliers</title>
<meta name="description" content="{e(name)}{', ' + e(desc) if desc else ''}. At Northern Suppliers, Mareeba and Atherton. Add it to your order list for click and collect.">
<link rel="canonical" href="{url}">
<meta property="og:type" content="product"><meta property="og:title" content="{e(name)}"><meta property="og:url" content="{url}">{'<meta property="og:image" content="' + img + '">' if img else ''}
<link rel="icon" href="../favicon-32.png">
<link rel="stylesheet" href="p.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')}</script>
</head>
<body>
<header><div class="w"><a class="brand" href="../"><img src="../logo-160.webp" alt="" width="40" height="40">Northern Suppliers</a><a class="all" href="../#top-sellers">All products</a></div></header>
<main><div class="w"><div class="card">
<div class="ph">{'<img src="../img/' + str(pid) + '.webp" alt="' + e(name) + '" width="800" height="800">' if img else '<span>Photo coming soon</span>'}</div>
<div class="t">
<p class="cat"><a href="../#c={urllib.parse.quote(cat)}">{e(cat)}</a>, {e(typ)}</p>
<h1>{e(name)}</h1>
{'<p class="d">' + e(desc) + '</p>' if desc else ''}
{'<p class="pk">Other pack sizes: ' + ', '.join('<a href="' + str(x['pid']) + '.html">' + e(x['desc']) + '</a>' for x in sib) + '</p>' if sib else ''}
<dl>{'<dt>Brand</dt><dd>' + e(brand) + '</dd>' if brand else ''}<dt>SKU</dt><dd>{e(p['sku'])}</dd><dt>Product ID</dt><dd>{pid}</dd></dl>
<a class="go" href="../#p={pid}">Add to order list</a>
<p class="f">We confirm price and stock before you collect. No online payment.</p>
<p class="s"><span>Mareeba <a href="tel:+61740922392">(07) 4092 2392</a></span><span>Atherton <a href="tel:+61740917900">(07) 4091 7900</a></span></p>
</div>
</div></div></main>
<footer><div class="w">&copy; Northern Suppliers Pty Ltd. Mareeba and Atherton, Queensland. <a href="../">Home</a></div></footer>
</body>
</html>
'''
        fn = f'{pid}.html'; keep.add(fn); path = os.path.join(out, fn)
        if not os.path.exists(path) or open(path, encoding='utf-8').read() != page:
            open(path, 'w', encoding='utf-8').write(page)
    for fn in os.listdir(out):
        if fn.endswith('.html') and fn not in keep: os.remove(os.path.join(out, fn))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          f'  <url><loc>{SITE}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>']
    sm += [f'  <url><loc>{SITE}p/{fn}</loc><lastmod>{today}</lastmod></url>' for fn in sorted(keep, key=lambda x: int(x[:-5]))]
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(sm + ['</urlset>', '']))
    print(len(keep), 'product pages')
if __name__ == '__main__': build()
