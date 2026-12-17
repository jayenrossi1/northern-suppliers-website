#!/usr/bin/env python3
"""Build the photos-needed list as one web page (for computers without Excel).

Usage: python3 _tools/listpage.py [out.html]
Same rows, order and search words as the spreadsheet from batch.xlsx(), cut into batches of 20.
"""
import sys, os, json, html, datetime
from urllib.parse import quote_plus
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batch

G = 'https://www.google.com/search?tbm=isch&udm=2&q='
LABEL = {1: 'Easy', 2: 'Medium', 3: 'Hard'}
BATCH = 20   # most images one chat message takes
E = html.escape

def build(out):
    s, i, j, P = batch.load()
    root = batch.ROOT
    bcp = os.path.join(root, '_tools', 'barcodes.json'); BAR = json.load(open(bcp)) if os.path.exists(bcp) else {}
    lp = os.path.join(root, '_tools', 'later.json'); LATER = set(json.load(open(lp))) if os.path.exists(lp) else set()
    allrows = batch.needed(P)
    rows = [p for p in allrows if p['pid'] not in LATER]; later = [p for p in allrows if p['pid'] in LATER]
    have = sum(1 for p in P if p.get('img'))
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)
    stamp = now.strftime('%-d %B %Y, %-I:%M %p').replace('AM', 'am').replace('PM', 'pm')

    def row(n, p):
        q = batch.search_words(p); bc = BAR.get(str(p['pid']), '')
        meta = ' · '.join(x for x in [p.get('desc') or '', 'SKU ' + p['sku'] if p.get('sku') else ''] if x)
        pw = batch.part_words(p)
        b = (f'<a class="b2" href="{E(G + quote_plus(bc))}" target="_blank" rel="noopener">Barcode</a>' if bc
             else f'<a class="b2" href="{E(G + quote_plus(pw))}" target="_blank" rel="noopener">Part no.</a>' if pw else '<span class="b2 off"></span>')
        return (f'<li id="p{p["pid"]}"><input type="checkbox" id="c{p["pid"]}" aria-label="Photo found for {E(p["name"])}">'
                f'<i>{n}</i><div><b>{E(p["name"])}</b><small>{E(meta)}</small><code>{E(q)}</code></div>'
                f'<a class="b1" href="{E(G + quote_plus(q))}" target="_blank" rel="noopener">Search</a>{b}'
                f'<button type="button" class="b3">Copy words</button></li>')

    # batches of BATCH rows, in list order: one batch = one upload (the chat takes 20 images at a time)
    sec = []; opts = ['<option value="">All batches</option>']
    for bi in range(0, len(rows), BATCH):
        ps = rows[bi:bi + BATCH]; gi = bi // BATCH + 1; lo, hi = bi + 1, bi + len(ps)
        types = []
        for p in ps:
            if p['type'] not in types: types.append(p['type'])
        what = ', '.join(types[:3]) + (' and more' if len(types) > 3 else '')
        eases = sorted({batch.ease(p) for p in ps})
        pills = ''.join(f'<span class="pill e{e}">{LABEL[e]}</span>' for e in eases)
        opts.append(f'<option value="g{gi}">Batch {gi}: {lo} to {hi} ({E(what)})</option>')
        lis = [row(bi + k, p) for k, p in enumerate(ps, 1)]
        sec.append(f'<section id="g{gi}" class="grp"><h2>Batch {gi}{pills}<em>{lo} to {hi} · {E(what)}</em></h2><ul>{"".join(lis)}</ul></section>')
    if later:
        opts.append(f'<option value="later">Come back later ({len(later)})</option>')
        lis = [row(k, p) for k, p in enumerate(later, 1)]
        sec.append(f'<section id="later" class="grp"><h2><span class="pill e0">Set aside</span>Come back later<em>{len(later)}</em></h2><ul>{"".join(lis)}</ul></section>')

    page = TEMPLATE
    for k, v in {'%STAMP%': stamp, '%NEED%': str(len(rows)), '%LATER%': str(len(later)), '%HAVE%': str(have), '%ALL%': str(len(P)),
                 '%PCT%': str(round(100 * have / len(P))), '%OPTS%': ''.join(opts), '%SECTIONS%': '\n'.join(sec)}.items():
        page = page.replace(k, v)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'w').write(page)
    print(f'{out}: {len(rows)} needed, {len(later)} set aside, {len(page) // 1024} KB')

TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Northern Suppliers photos needed</title>
<meta name="claude:search" content="A working list of products on the Northern Suppliers website that still need a photo. Each row has the product name, pack details, ready-made Google Images search words, a Search link, a Barcode link and a Copy button, with a tick box to mark the ones already found. Rows run from easiest to hardest in batches of 20 and can be filtered by batch or by typing. A browser version of the photos-needed spreadsheet.">
<style>
/* layout: one scanning column, sticky filter bar, rows as a 6-part grid that stacks on phones */
:root{--bg:#f4f6fa;--card:#fff;--ink:#14213a;--mute:#5a6680;--line:#d9dfea;--brand:#0b2a5c;--on-brand:#fff;--soft:#e8eef9;
--ok:#1f7a3d;--warn:#8a5a00;--bad:#a32330;--ok-bg:#dcf3e2;--warn-bg:#fdefc8;--bad-bg:#f9dadd;--aside-bg:#e3e6ee;
--sans:"Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;--mono:ui-monospace,"Cascadia Mono",Consolas,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#0d1422;--card:#151e31;--ink:#e8edf7;--mute:#9aa6bf;--line:#2a3550;--brand:#8fb4ff;--on-brand:#0b1730;--soft:#1c2842;
--ok:#7fd69a;--warn:#f0c264;--bad:#ff9aa4;--ok-bg:#173524;--warn-bg:#3a2e10;--bad-bg:#3d1a20;--aside-bg:#232c42}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#0d1422;--card:#151e31;--ink:#e8edf7;--mute:#9aa6bf;--line:#2a3550;--brand:#8fb4ff;--on-brand:#0b1730;--soft:#1c2842;
--ok:#7fd69a;--warn:#f0c264;--bad:#ff9aa4;--ok-bg:#173524;--warn-bg:#3a2e10;--bad-bg:#3d1a20;--aside-bg:#232c42}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 var(--sans)}
a{color:var(--brand)} :focus-visible{outline:3px solid var(--brand);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<style>
header{max-width:1100px;margin:0 auto;padding:22px 16px 6px}
h1{font-size:26px;line-height:1.2;margin:0 0 6px;text-wrap:balance}
header p{margin:0;color:var(--mute);max-width:65ch}
.sum{display:flex;flex-wrap:wrap;gap:8px 22px;margin-top:14px;font-variant-numeric:tabular-nums}
.sum b{font-size:22px;display:block;line-height:1.1} .sum span{color:var(--mute);font-size:13px}
</style>
<header>
<h1>Photos needed</h1>
<p>Products on the Northern Suppliers site that still need a photo, easiest first, split into batches of 20 because that is the most photos one message takes. Press Search on a row to open Google Images with the right words filled in. Try Barcode if the first search misses.</p>
<div class="sum">
<div><b>%NEED%</b><span>on the main list</span></div>
<div><b>%LATER%</b><span>set aside for later</span></div>
<div><b>%HAVE%</b><span>of %ALL% already have a photo (%PCT%%)</span></div>
<div><b id="ticked">0</b><span>ticked as found on this computer</span></div>
</div>
</header>
<style>
.bar{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line)}
.bar div{max-width:1100px;margin:0 auto;padding:10px 16px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.bar input[type=search],.bar select{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px 11px;min-height:42px}
.bar input[type=search]{flex:1 1 220px;min-width:0} .bar select{flex:0 1 300px;min-width:0;max-width:100%}
.bar label{display:flex;gap:7px;align-items:center;min-height:42px;white-space:nowrap}
.bar input[type=checkbox]{width:19px;height:19px;accent-color:var(--brand)}
#none{max-width:1100px;margin:22px auto;padding:0 16px;color:var(--mute)}
</style>
<div class="bar"><div>
<input type="search" id="q" placeholder="Filter by name, brand or SKU" aria-label="Filter the list">
<select id="grp" aria-label="Show one batch">%OPTS%</select>
<label for="hide"><input type="checkbox" id="hide"> Hide ticked</label>
</div></div>
<p id="none" hidden>Nothing matches that filter.</p>
<style>
main{max-width:1100px;margin:0 auto;padding:4px 16px 40px}
h2{font-size:17px;margin:26px 0 8px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
h2 em{font-style:normal;font-weight:400;color:var(--mute);font-variant-numeric:tabular-nums}
.pill{font-size:12px;font-weight:600;padding:2px 9px;border-radius:99px}
.e1{background:var(--ok-bg);color:var(--ok)} .e2{background:var(--warn-bg);color:var(--warn)} .e3{background:var(--bad-bg);color:var(--bad)} .e0{background:var(--aside-bg);color:var(--mute)}
ul{list-style:none;margin:0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
li{display:grid;grid-template-columns:22px 34px minmax(0,1fr) auto auto auto;gap:10px;align-items:center;padding:9px 12px;border-top:1px solid var(--line)}
li:first-child{border-top:0}
li>input{width:19px;height:19px;margin:0;accent-color:var(--brand)}
li>i{font-style:normal;color:var(--mute);font-size:12px;text-align:right;font-variant-numeric:tabular-nums}
li b{display:block;font-weight:600;overflow-wrap:anywhere}
li small{display:block;color:var(--mute);font-size:13px;overflow-wrap:anywhere}
li code{display:block;font:12px/1.4 var(--mono);color:var(--mute);margin-top:2px;overflow-wrap:anywhere}
.b1,.b2,.b3{font:inherit;font-size:14px;font-weight:600;text-decoration:none;text-align:center;border-radius:8px;padding:8px 12px;min-height:38px;min-width:76px;cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--brand)}
.b1{background:var(--brand);border-color:var(--brand);color:var(--on-brand)}
.b1:hover{filter:brightness(1.12)} .b2:hover,.b3:hover{background:var(--soft)}
.b2.off{visibility:hidden;border:0;padding:0;min-height:0}
li.done b,li.done small,li.done code{text-decoration:line-through;opacity:.55}
@media (max-width:700px){li{grid-template-columns:22px repeat(3,minmax(0,1fr));row-gap:8px;align-items:start} li>i{display:none} li>div{grid-column:2/-1}
li>input{margin-top:3px} .b1{grid-column:2} .b1,.b2,.b3{min-width:0;padding:8px 4px} .bar{position:static}}
footer{max-width:1100px;margin:0 auto;padding:0 16px 40px;color:var(--mute);font-size:13px}
</style>
<main id="list">
%SECTIONS%
</main>
<footer>List built %STAMP% (Brisbane time). Ticks are saved in this browser only. They are a note for you and do not change the website.</footer>
<script>
(function(){
var KEY='ns-photos-found',found={};
try{(JSON.parse(localStorage.getItem(KEY)||'[]')||[]).forEach(function(id){found[id]=1})}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(Object.keys(found)))}catch(e){}}
var items=[].slice.call(document.querySelectorAll('#list li')),secs=[].slice.call(document.querySelectorAll('.grp'));
var q=document.getElementById('q'),grp=document.getElementById('grp'),hide=document.getElementById('hide'),none=document.getElementById('none'),tick=document.getElementById('ticked');
items.forEach(function(li){li._t=li.querySelector('div').textContent.toLowerCase();var id=li.id.slice(1);if(found[id]){li.classList.add('done');li.firstChild.checked=true}});
function count(){tick.textContent=items.filter(function(li){return li.firstChild.checked}).length}
function apply(){
  var words=q.value.toLowerCase().split(/\s+/).filter(Boolean),g=grp.value,h=hide.checked,any=false;
  secs.forEach(function(s){
    var show=0;
    if(!g||s.id===g){[].forEach.call(s.querySelectorAll('li'),function(li){
      var ok=!(h&&li.firstChild.checked)&&words.every(function(w){return li._t.indexOf(w)>-1});
      li.hidden=!ok;if(ok)show++;});}
    s.hidden=!show;if(show)any=true;});
  none.hidden=any;
}
document.getElementById('list').addEventListener('change',function(e){
  var li=e.target.closest('li');if(!li||e.target.type!=='checkbox')return;
  var id=li.id.slice(1);if(e.target.checked){found[id]=1}else{delete found[id]}
  li.classList.toggle('done',e.target.checked);save();count();if(hide.checked)apply();
});
document.getElementById('list').addEventListener('click',function(e){
  var b=e.target.closest('.b3');if(!b)return;
  var text=b.closest('li').querySelector('code').textContent;
  function ok(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy words'},1400)}
  function manual(){var r=document.createRange();r.selectNodeContents(b.closest('li').querySelector('code'));var s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Press Ctrl+C';setTimeout(function(){b.textContent='Copy words'},2500)}
  try{navigator.clipboard.writeText(text).then(ok,manual)}catch(err){manual()}
});
q.addEventListener('input',apply);grp.addEventListener('change',apply);hide.addEventListener('change',apply);
count();
})();
</script>
</body>
</html>
'''

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/photo-list/index.html')
