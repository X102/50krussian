# Cách chạy: pip install wordfreq lemminflect && python3 tools/build_en.py "B1-Pho thong Anh Viet (En-En) X6_4.json" data
# Dựng dữ liệu tiếng Anh cho 50krussian từ từ điển B1 Anh-Việt (DSL đã chuyển JSON) + wordfreq + lemminflect
import json, re, sys, os, collections, gzip
from wordfreq import word_frequency, top_n_list
from lemminflect import getAllInflections, getAllLemmas
src, outdir = sys.argv[1], sys.argv[2]
d = json.load(open(src))
VI = re.compile(r'[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]', re.I)
WORD = re.compile(r"^[a-z][a-z'\-]*[a-z]$|^[a-z]$")

def redirect_target(txt):
    m = re.search(r'\[i\]\s*(?:xem|\(xem\))\s+([a-z\-\' ]+?)\s*(?:\[/trn1\])?\[/i\]', txt)
    body = re.sub(r'\[[^\]]+\]', '', txt)
    if m and body.count('►') == 0: return m.group(1).strip()
    return None

entries = {}
redirects = {}
for k, v in d.items():
    kl = k.strip().lower()
    if not WORD.match(kl): continue
    t = redirect_target(v)
    if t:
        redirects[kl] = t; continue
    if kl in entries and len(entries[kl]) >= len(v): continue
    entries[kl] = v
# mục trùng nội dung với nguyên thể (children = nội dung của child) -> coi là dạng
content_owner = {}
for k, v in entries.items():
    content_owner.setdefault(v, []).append(k)
dup_forms = {}
for v, ks in content_owner.items():
    if len(ks) > 1:
        # nguyên thể = từ có IPA khớp/ ngắn nhất là tên gốc
        base = min(ks, key=lambda x: (len(x), x))
        for k in ks:
            if k != base: dup_forms[k] = base
for k in dup_forms: entries.pop(k, None)
print('headwords', len(entries), 'redirects', len(redirects), 'dup', len(dup_forms))

def infl(lemma):
    out = set()
    for tag, forms in getAllInflections(lemma).items():
        out.update(f.lower() for f in forms if ' ' not in f and ('-' not in f or '-' in lemma))
    out.discard(lemma)
    return out

forms_of = {lemma: infl(lemma) for lemma in entries}
base_f = {lemma: word_frequency(lemma, 'en') for lemma in entries}
owner = {}
for lemma, fs in forms_of.items():
    for f in fs:
        if f in entries: continue          # dạng là mục riêng (left, saw): không cộng dồn
        if f not in owner or base_f[lemma] > base_f[owner[f]]: owner[f] = lemma
score = dict(base_f)
for f, lemma in owner.items():
    score[lemma] += word_frequency(f, 'en')
for lemma in entries:
    if len(lemma) == 1 and lemma not in ('a', 'i'):
        score[lemma] *= 0.01
    if '-' in lemma:   # wordfreq ước lượng từ ghép bằng các thành phần -> quá cao
        score[lemma] *= 10 ** (-2.0 * lemma.count('-'))
# thêm dạng từ redirect/dup
for f, base in list(redirects.items()) + list(dup_forms.items()):
    if base in forms_of: forms_of[base].add(f)

ranked = sorted(entries, key=lambda w: (-score[w], w))
ranked = ranked[:50000]
nz = sum(1 for w in ranked if score[w] > 0)
print('ranked', len(ranked), 'with freq', nz)

# --- chuyển DSL -> HTML giống bản Nga
def dsl2html(txt):
    lines = txt.split('\n')
    out = []
    pending_idiom = False
    for ln in lines:
        ipa = re.search(r'\[c blue\](.*?)\[/c\]', ln)
        if ipa and '[m1]' in ln:
            out.append(f'<span class="ipa">/{ipa.group(1)}/</span>'); continue
        s = re.sub(r'\[/?(m\d?|trn\d?|com|p|c[^\]]*|ex|\*|lang[^\]]*|ref|u|sup|sub)\]', '', ln)
        s = s.replace('\\[', '[').replace('\\]', ']').strip()
        s = re.sub(r'\[i\](.*?)\[/i\]', r'<i>\1</i>', s)
        s = re.sub(r'\[b\](.*?)\[/b\]', r'<b>\1</b>', s)
        s = re.sub(r'\[/?[a-z]+\]', '', s)
        if not s: continue
        if s.startswith('<i>') and '►' not in s:
            out.append(s); pending_idiom = False; continue
        s = s.lstrip('►').strip()
        if ' — ' in s:
            out.append(f'<div class="example">🔹 • {s}</div>')
        elif not VI.search(s) and re.search(r'[a-z]', s) and not s.startswith('('):
            out.append(f'<div class="idiom">🔸 <b>{s}</b></div>'); pending_idiom = True
        elif pending_idiom:
            out.append(f'<div class="idiom-mean">{s}</div>'); pending_idiom = False
        else:
            out.append(f'<b>►</b> {s}')
    return '\n'.join(out)

data = []
for w in ranked:
    data.append({'lemma': 'I' if w == 'i' else w, 'ipm': round(score[w] * 1e6, 2), 'meaning': dsl2html(entries[w])})
os.makedirs(outdir, exist_ok=True)
json.dump(data, open(os.path.join(outdir, 'en_learning_data.json'), 'w'), ensure_ascii=False, separators=(',', ':'))

idx = {w: i for i, w in enumerate(ranked)}
def enc(lemma, w):
    p = 0
    while p < min(len(lemma), len(w)) and lemma[p] == w[p]: p += 1
    k = len(lemma) - p
    return (str(k) + w[p:]) if k < 10 else ('=' + w)
lines = []
for w in ranked:
    fs = sorted(f for f in forms_of[w] if f not in idx and WORD.match(f))
    if fs: lines.append(f'{idx[w]}\t' + ' '.join(enc(w, f) for f in fs))
s = '\n'.join(lines)
open(os.path.join(outdir, 'en_forms.txt'), 'w').write(s)
print('forms lines', len(lines), 'MB', len(s.encode())/1e6)
dsz = os.path.getsize(os.path.join(outdir, 'en_learning_data.json'))
print('data MB', dsz/1e6, 'gz', len(gzip.compress(open(os.path.join(outdir, 'en_learning_data.json'),'rb').read()))/1e6)
print('top 60:', ranked[:60])
for w in ['go', 'run', 'the', 'book']:
    print('-----', w, data[idx[w]]['meaning'][:700])
