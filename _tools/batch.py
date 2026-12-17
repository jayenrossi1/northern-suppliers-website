#!/usr/bin/env python3
"""Attach product photos and rebuild the photos-needed list.

usage: python3 _tools/batch.py '<json>' [xlsx_out]
json:  [[source_image, [pid, ...], mode], ...]   mode: "white" (default), "cut" or "photo"
  white  photo already on a white background: trim and square it
  cut    remove the background first, then place on white
  photo  keep the photo as it is, centre-cropped square
The catalogue lives inside index.html (var PRODUCTS=[...]); this updates it in place.
"""
import sys, json, re, os, datetime
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, 'index.html')
CATS = ['Pool','Chemicals','Washroom & hygiene','Catering & packaging','Cleaning','Jars, bottles & caps','Bags & paper','Kitchen & knives','Food & beverage','Matting & storage']
_sess = None

def load():
    s = open(IDX, encoding='utf-8').read()
    i = s.find('var PRODUCTS=') + len('var PRODUCTS='); j = s.find('];', i) + 1
    return s, i, j, json.loads(s[i:j])

def cut(im):
    global _sess
    from rembg import remove, new_session
    if _sess is None: _sess = new_session('isnet-general-use')
    c = remove(im.convert('RGB'), session=_sess)
    bg = Image.new('RGBA', c.size, (255, 255, 255, 255)); bg.alpha_composite(c)
    return bg.convert('RGB')

def prep(path, mode='white'):
    im = Image.open(path)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg
    im = im.convert('RGB')
    if mode == 'photo':
        w, h = im.size; s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
        return im.resize((800, 800), Image.LANCZOS)
    if mode == 'cut': im = cut(im)
    g = im.convert('L').point(lambda v: 255 if v < 244 else 0)
    box = g.getbbox()
    if box: im = im.crop(box)
    w, h = im.size; side = int(max(w, h) * 1.12)
    sq = Image.new('RGB', (side, side), (255, 255, 255)); sq.paste(im, ((side - w) // 2, (side - h) // 2))
    return sq.resize((800, 800), Image.LANCZOS)

def stamp(s):
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=10)
    t = 'Site updated ' + now.strftime('%-d %b %Y, %-I:%M %p').replace('AM', 'am').replace('PM', 'pm')
    return re.sub(r'Site updated[^<]*', t, s, count=1)

EASY_BRANDS = ['Victorinox', 'Kilner', 'Pyrolux', 'Bakemaster', 'Scanpan', 'Chasseur', 'Avanti', 'Typhoon', 'Brabantia', 'OXO', 'Glasslock',
               'Joie', 'Stanley', 'Cuisinart', 'Bohemia', 'Gefu', 'Prepara', 'Swissmar', "Chef's Choice", 'Zippo', 'Wenger', 'True Utility']
GROUP_ORDER = ['Knives', 'Sharpening', 'Pocket knives and tools', 'Cookware', 'Bakeware', 'Kilner jars and preserving', 'Drink bottles and cups',
               'Tea and coffee', 'Lunch boxes', 'Glassware and bar', 'Tableware and serving', 'Storage', 'Kitchen tools', 'Butcher supplies', 'Napkins']

def ease(p):
    """1 easy: well-known brand with its own product pictures. 2 medium. 3 hard: Dolphin spare parts."""
    if p['type'] == 'Dolphin parts and accessories': return 3
    if p['type'] == 'Dolphin pool cleaners' or p.get('brand') in EASY_BRANDS: return 1
    return 2

def needed(P):
    need = [p for p in P if not p.get('img')]
    def key(p):
        g = GROUP_ORDER.index(p['type']) if p['type'] in GROUP_ORDER else len(GROUP_ORDER) + CATS.index(p['cat'])
        b = EASY_BRANDS.index(p['brand']) if p.get('brand') in EASY_BRANDS else 99
        return (ease(p), g, b, (p.get('brand') or 'zzz').lower(), p['name'].lower())
    return sorted(need, key=key)

COLOURS = ['black', 'white', 'red', 'blue', 'green', 'yellow', 'orange', 'purple', 'pink', 'grey', 'silver', 'gold', 'navy blue', 'teal',
           'champagne', 'sage', 'mint', 'lavender', 'aqua', 'brown', 'clear', 'denim', 'ebony', 'graphite']
CODE_BRANDS = ['Bakemaster', 'Avanti', 'Pyrolux', 'Scanpan', 'Typhoon', 'Chasseur', 'Glasslock', 'Joie', 'OXO', 'Brabantia', 'Gefu', 'Prepara',
               'Edge Master', 'ChefTech', 'Wilkie Brothers', 'Peer Sorensen', 'Cuisinart', 'Stanley', 'Kilner', 'Bohemia', 'Swissmar']

def search_words(p):
    """Words to paste into Google Images so the exact product comes up first: brand, maker's code, name, colour."""
    brand = p.get('brand') or ''; name = p['name']; sku = (p.get('sku') or '').strip(); desc = (p.get('desc') or '').lower()
    over = _overrides().get(str(p['pid']))          # hand-written words for products the rules below search badly
    if over: return over
    rest = name[len(brand):].strip(' -,') if brand and name.lower().startswith(brand.lower()) else name
    rest = re.sub(r'\bPC\b', 'perfect crust', rest)
    col = next((c for c in COLOURS if re.search(r'(^|, )' + c + r'(,|$)', desc) and c not in name.lower()), '')
    if p['type'] == 'Dolphin parts and accessories':
        # the maker's part number does the finding; shop listings drop the -ASSY / -EX / -DIY endings and our model shorthand
        num = re.sub(r'-(ASSY|EX|DIY)$', '', sku)
        words = re.sub(r'^Dolphin ', '', name)
        words = re.sub(r'\b(assembly|EX|Diag|Dyn|2010|basic|C\. Gr6|kit|2\.5H|LED)\b', ' ', words)
        words = re.sub(r'[,/]', ' ', words)
        return ' '.join(('Maytronics ' + num + ' ' + words).split())
    if brand == 'Victorinox':
        code = re.sub(r'\.C1$', '', sku)
        return ' '.join(x for x in ['Victorinox', code if re.match(r'^\d\.\d{4}', code) else '', rest, col] if x)
    if brand == 'Paw':
        return ' '.join(x for x in ['PAW lunch napkin 33x33', name.split(',')[-1].strip(), col] if x)
    code = sku if brand in CODE_BRANDS and re.fullmatch(r'\d{4,6}', sku) else ''
    return ' '.join(x for x in [brand, code, rest, col] if x)

_OVER = None
def _overrides():
    global _OVER
    if _OVER is None:
        fp = os.path.join(ROOT, '_tools', 'search_words.json')
        _OVER = json.load(open(fp)) if os.path.exists(fp) else {}
    return _OVER

def part_words(p):
    """Second search for Dolphin parts: the exact part number in quotes."""
    sku = (p.get('sku') or '').strip()
    return '"' + re.sub(r'-(ASSY|EX|DIY)$', '', sku) + '" Maytronics' if p['type'] == 'Dolphin parts and accessories' and sku else ''

def xlsx(P, out):
    import openpyxl
    from urllib.parse import quote_plus
    from openpyxl.styles import Font, PatternFill, Alignment
    bcp = os.path.join(ROOT, '_tools', 'barcodes.json')
    BAR = json.load(open(bcp)) if os.path.exists(bcp) else {}
    G = 'https://www.google.com/search?tbm=isch&udm=2&q='
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Photos needed'
    ws.append(['#', 'How easy', 'Group', 'Product', 'Search words (copy into Google Images)', 'Click to search', 'Barcode search', 'Pack / details', 'SKU', 'Product ID', 'Sent?'])
    label = {1: 'Easy', 2: 'Medium', 3: 'Hard'}; fill = {1: 'D9F2D9', 2: 'FFF2CC', 3: 'F8D7DA'}
    lp = os.path.join(ROOT, '_tools', 'later.json')
    LATER = set(json.load(open(lp))) if os.path.exists(lp) else set()   # product IDs set aside to come back to
    allrows = needed(P); link = Font(color='0563C1', underline='single')
    rows = [p for p in allrows if p['pid'] not in LATER]; later = [p for p in allrows if p['pid'] in LATER]
    HEAD = [c.value for c in ws[1]]
    def fill_sheet(ws, rows):
      for n, p in enumerate(rows, 1):
          e = ease(p); q = search_words(p); bc = BAR.get(str(p['pid']), '')
          ws.append([n, label[e], p['type'], p['name'], q, 'Search', 'Barcode' if bc else '', p['desc'], p['sku'], p['pid'], None])
          ws.cell(row=n + 1, column=2).fill = PatternFill('solid', fgColor=fill[e])
          c = ws.cell(row=n + 1, column=6); c.hyperlink = G + quote_plus(q); c.font = link
          if bc:
              c = ws.cell(row=n + 1, column=7); c.hyperlink = G + quote_plus(bc); c.font = link
          elif part_words(p):
              c = ws.cell(row=n + 1, column=7); c.value = 'Part no.'; c.hyperlink = G + quote_plus(part_words(p)); c.font = link
      for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B2A5C'); c.alignment = Alignment(wrap_text=True, vertical='center')
      for col, w in zip('ABCDEFGHIJK', [6, 10, 24, 52, 58, 12, 12, 30, 16, 12, 8]): ws.column_dimensions[col].width = w
      ws.row_dimensions[1].height = 32
      ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
    fill_sheet(ws, rows)
    # one line per group, in the same order, so the size of each job is clear
    ws2 = wb.create_sheet('Groups'); ws2.append(['How easy', 'Group', 'Photos needed', 'Starts at row #'])
    seen = {}
    for n, p in enumerate(rows, 1):
        k = (label[ease(p)], p['type'])
        if k not in seen: seen[k] = [0, n]
        seen[k][0] += 1
    for (e, g), (cnt, start) in seen.items():
        ws2.append([e, g, cnt, start]); ws2.cell(row=ws2.max_row, column=1).fill = PatternFill('solid', fgColor=fill[{'Easy': 1, 'Medium': 2, 'Hard': 3}[e]])
    ws2.append(['', 'Total', len(rows), ''])
    for c in ws2[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='0B2A5C')
    for col, w in zip('ABCD', [10, 30, 15, 16]): ws2.column_dimensions[col].width = w
    ws2.freeze_panes = 'A2'
    if later:
        ws2.insert_rows(ws2.max_row + 1); ws2.append(['', 'Set aside (Come back later sheet)', len(later), ''])
        ws3 = wb.create_sheet('Come back later'); ws3.append(HEAD); fill_sheet(ws3, later)
    wb.save(out)

def main():
    jobs = json.loads(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else None
    s, i, j, P = load(); by = {p['pid']: p for p in P}
    logp = os.path.join(ROOT, '_tools', 'received.json')
    log = json.load(open(logp)) if os.path.exists(logp) else {}
    for job in jobs:
        src, pids = job[0], job[1]; mode = job[2] if len(job) > 2 else 'white'
        im = prep(src, mode)
        for pid in pids:
            assert pid in by, pid
            im.save(os.path.join(ROOT, 'img', f'{pid}.webp'), quality=86, method=6)
            im.resize((400, 400), Image.LANCZOS).save(os.path.join(ROOT, 'img', 'm', f'{pid}.webp'), quality=82, method=6)
            im.resize((160, 160), Image.LANCZOS).save(os.path.join(ROOT, 'img', 't', f'{pid}.webp'), quality=80, method=6)
            by[pid]['img'] = f'img/t/{pid}.webp'; log[str(pid)] = os.path.basename(src)
            print('ok', pid, by[pid]['name'])
    s = s[:i] + json.dumps(P, ensure_ascii=False, separators=(',', ':')) + s[j:]
    open(IDX, 'w', encoding='utf-8').write(stamp(s))
    json.dump(log, open(logp, 'w'), indent=0, sort_keys=True)
    print(sum(1 for p in P if p.get('img')), 'of', len(P), 'have photos')
    if out: xlsx(P, out)
    import pages; pages.build(P)

if __name__ == '__main__': main()
