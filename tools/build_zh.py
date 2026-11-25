# Dựng dữ liệu tiếng Trung cho 50krussian từ từ điển Trung-Việt (DSL, giản thể) + wordfreq + HSK
# Cách chạy: pip install wordfreq jieba opencc-python-reimplemented
#            python3 tools/build_zh.py "Chinese Vietnamese (simplified)_v16.txt" complete-hsk-vocabulary/complete.json data CVDICT/CVDICT.u8
import json, re, sys, os, collections, gzip, unicodedata
from wordfreq import word_frequency, get_frequency_dict
from opencc import OpenCC
src, hskfile, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
cvfile = sys.argv[4] if len(sys.argv) > 4 else None   # CVDICT.u8 (tuỳ chọn) để bổ sung từ hiện đại
s2t = OpenCC('s2t')
CJK = re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
VI = re.compile(r'[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]', re.I)
POS = {'名': 'danh từ', '动': 'động từ', '形': 'tính từ', '副': 'phó từ', '代': 'đại từ', '数': 'số từ', '量': 'lượng từ',
       '介': 'giới từ', '连': 'liên từ', '助': 'trợ từ', '叹': 'thán từ', '拟声': 'từ tượng thanh', '象声': 'từ tượng thanh',
       '数量': 'số lượng từ', '方': 'phương ngữ', '书': 'văn viết', '口': 'khẩu ngữ', '旧': 'cũ', '谦': 'khiêm từ', '敬': 'kính từ'}

text = open(src, encoding='utf-16').read()
entries = collections.OrderedDict(); cur = None; buf = []
for ln in text.split('\n'):
    ln = ln.rstrip('\r')
    if ln.startswith('#'): continue
    if ln and not ln[0].isspace():
        if cur is not None: entries.setdefault(cur, []).append(buf)
        cur = ln.strip(); buf = []
    elif ln.strip():
        buf.append(ln.strip())
if cur: entries.setdefault(cur, []).append(buf)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def link(w): return f'<a class="lemma-link" onclick="lookup(\'{w}\')">{w}</a>'
def toneless(p):
    p = unicodedata.normalize('NFD', p.replace('ü', 'v').replace('Ü', 'v'))
    p = ''.join(c for c in p if unicodedata.category(c) != 'Mn')
    return re.sub(r"[^a-zv]", '', p.lower())

def convert(bufs):
    html, pys, hvs = [], [], []
    for buf in bufs:
        mode = None; prev_zh = None
        for raw in buf:
            s = re.sub(r'\[/?(b|c|trn|sup|i)\]', '', raw).strip()
            if not s: continue
            m = re.fullmatch(r'\{(.+?)\}', s)
            if m:
                pys.append(m.group(1)); html.append(f'<span class="ipa">{esc(m.group(1))}</span>'); continue
            m = re.match(r'Bộ:\s*(.+?)\s*(?:-\s*|\()\s*([^()]+?)\)?\s*$', s)
            if m: html.append(f'<span class="meta">Bộ {esc(m.group(1).strip())} ({esc(m.group(2).strip())})</span>'); continue
            if s.startswith('Từ phồn thể'): continue      # file đã chuyển hết sang giản thể nên dòng này sai; phồn thể lấy từ OpenCC
            if s.startswith('Từ loại'): continue
            m = re.match(r'Số nét:\s*(\d+)', s)
            if m: html.append(f'<span class="meta">· {m.group(1)} nét</span>'); continue
            m = re.match(r'(?i)Hán Việt:\s*(.+)', s)
            if m:
                hvs.append(m.group(1).strip()); html.append(f'<span class="hv">Hán Việt: <b>{esc(m.group(1).strip())}</b></span>'); continue
            if s in POS:
                html.append(f'<br><i>{s} ({POS[s]})</i>'); continue
            if re.fullmatch(r'(?i)\(?\s*(Ghi chú|Từ ghép|Phân biệt|Chú ý)\s*:?\s*\)?', s):
                s = s.strip('() ').rstrip(':').strip().capitalize() + ':'
                mode = 'compounds' if s == 'Từ ghép:' else None
                html.append(f'<br><i>{s}</i>'); continue
            if mode == 'compounds' and CJK.search(s) and not VI.search(s):
                html.append(' ' + ' · '.join(link(w.strip()) for w in re.split(r'[;；,，]', s) if w.strip())); continue
            if prev_zh is not None:
                if VI.search(s) or not CJK.search(s):
                    html.append(f'<div class="example">🔹 • {esc(prev_zh)} — {esc(s)}</div>'); prev_zh = None; continue
                html.append(f'<div class="example">🔹 • {esc(prev_zh)}</div>'); prev_zh = None
            if CJK.search(s) and not VI.search(s):
                prev_zh = s; continue
            # nghĩa: phần Việt + (。giải thích tiếng Trung)
            vi, zh = s, ''
            m = re.match(r'^(.*?)。\s*(.*[\u3400-\u9fff].*)$', s)
            if m: vi, zh = m.group(1), m.group(2)
            zh_html = f' <span class="zh-def">{esc(zh)}</span>' if zh else ''
            html.append(f'<b>►</b> {esc(vi)}{zh_html}')
        if prev_zh is not None: html.append(f'<div class="example">🔹 • {esc(prev_zh)}</div>')
        html.append('')
    return '\n'.join(h for h in html).strip(), pys, hvs

hsk = {}
for e in json.load(open(hskfile)):
    lv = e.get('level', [])
    new = sorted(int(x.split('-')[1]) for x in lv if x.startswith('new-'))
    old = sorted(int(x.split('-')[1]) for x in lv if x.startswith('old-'))
    tag = []
    if new: tag.append(f'HSK3.0: {new[0] if new[0] < 7 else "7-9"}')
    if old: tag.append(f'HSK2.0: {old[0]}')
    hsk[e['simplified']] = ' · '.join(tag)

# --- pinyin số -> dấu thanh
TONE = {'a': 'āáǎàa', 'e': 'ēéěèe', 'i': 'īíǐìi', 'o': 'ōóǒòo', 'u': 'ūúǔùu', 'v': 'ǖǘǚǜü'}
def num2mark(syl):
    m = re.fullmatch(r'([a-zA-Z:]+)([1-5])', syl)
    if not m: return syl.replace('u:', 'ü')
    base, t = m.group(1).replace('u:', 'v').replace('U:', 'V'), int(m.group(2))
    low = base.lower()
    if 'a' in low: i = low.index('a')
    elif 'e' in low: i = low.index('e')
    elif 'ou' in low: i = low.index('o')
    else:
        i = max(low.rfind(c) for c in 'iouv')
    if i < 0: return base.replace('v', 'ü')
    c = TONE[low[i]][t - 1]
    if base[i].isupper(): c = c.upper()
    return (base[:i] + c + base[i + 1:]).replace('v', 'ü')
def py_marks(p): return ''.join(num2mark(x) for x in p.split())

cv = {}
if cvfile:
    for ln in open(cvfile, encoding='utf-8'):
        if ln.startswith('#'): continue
        m = re.match(r'(\S+) (\S+) \[([^\]]*)\] /(.*)/\s*$', ln)
        if not m: continue
        trad, simp, py, defs = m.groups()
        cv.setdefault(simp, []).append((py, defs.split('/')))

def cv_html(simp):
    out = []
    for py, defs in cv[simp][:3]:
        out.append(f'<span class="ipa">{esc(py_marks(py))}</span>')
        for d in defs:
            if d.startswith('LT:'):
                out.append(f'<br><i>Lượng từ:</i> {esc(d[3:])}')
            elif d.strip():
                out.append(f'<b>►</b> {esc(d)}')
        out.append('')
    out.append('<div class="src">Nguồn: CVDICT (dịch máy từ CC-CEDICT, có thể chưa chính xác)</div>')
    return '\n'.join(out), [py_marks(p) for p, _ in cv[simp][:3]]

words = [w for w in entries if CJK.search(w) and len(w) <= 12 and not re.search(r'[A-Za-z0-9…\s]', w)]
vocab = get_frequency_dict('zh')
# từ có trong kho wordfreq: lấy tần suất thật; không có: ước lượng ghép từ thành phần, hạ 100 lần
main_set = set(words)
added = []
if cv:
    top_vocab = [w for w, f in sorted(vocab.items(), key=lambda x: -x[1])[:60000] if CJK.fullmatch(w[0]) and all(CJK.match(c) for c in w)]
    for w in list(hsk) + top_vocab:
        if w not in main_set and w in cv and w not in added:
            added.append(w)
    words = words + added
print('added from CVDICT', len(added))
added_set = set(added)
score = {w: vocab[w] if w in vocab else word_frequency(w, 'zh') * 0.01 for w in words}
for w in words:
    if w in hsk: score[w] = max(score[w], 1e-7)   # từ HSK luôn được giữ
ranked = sorted(words, key=lambda w: (-score[w], len(w), w))[:50000]
print('dict entries', len(entries), 'usable', len(words), 'ranked', len(ranked), 'with freq', sum(score[w] > 0 for w in ranked),
      'hsk in list', sum(w in hsk for w in ranked), 'of', len(hsk))

char_hv = {}
for w, bufs in entries.items():
    if len(w) == 1:
        _, _, hvs = convert(bufs)
        if hvs: char_hv[w] = hvs[0].split(',')[0].split(';')[0].strip().upper()
def word_hv(w):
    parts = [char_hv.get(c) for c in w]
    return ' '.join(parts) if all(parts) else None

data = []
for w in ranked:
    if w in added_set:
        html, pys = cv_html(w); hvs = []
    else:
        html, pys, hvs = convert(entries[w])
    if not hvs and len(w) > 1 and word_hv(w): hvs = [word_hv(w)]
    trad = s2t.convert(w)
    item = {'lemma': w, 'ipm': round(score[w] * 1e6, 2), 'meaning': html,
            'py': ' '.join(dict.fromkeys(pys)), 'pyk': ' '.join(dict.fromkeys(toneless(p) for p in pys))}
    if hvs: item['hv'] = ', '.join(dict.fromkeys(h.upper() for h in hvs))
    if w in added_set: item['src'] = 'cv'
    if w in hsk: item['hsk'] = hsk[w]
    if trad != w: item['trad'] = trad
    data.append(item)
os.makedirs(outdir, exist_ok=True)
p = os.path.join(outdir, 'zh_learning_data.json')
json.dump(data, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
# phồn thể -> giản thể, cùng định dạng forms (dạng viết đầy đủ bằng "=")
idx = {w: i for i, w in enumerate(ranked)}
lines = [f'{i}\t={d["trad"]}' for i, d in enumerate(data) if 'trad' in d and d['trad'] not in idx]
open(os.path.join(outdir, 'zh_forms.txt'), 'w').write('\n'.join(lines))
print('data MB', os.path.getsize(p) / 1e6, 'gz', len(gzip.compress(open(p, 'rb').read())) / 1e6, 'trad forms', len(lines))
print('top 80', ranked[:80])
for w in ['我', '学习', '电脑']:
    print('-----', w, json.dumps(data[idx[w]], ensure_ascii=False)[:1500])
