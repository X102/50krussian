# Tạo data/ru_forms.txt và data/ru_meta.json từ file dữ liệu chính.
# Cách chạy:  pip install pymorphy3  &&  python3 tools/build_ru_forms.py "russian_learning_data(5).json" data
# Định dạng ru_forms.txt: mỗi dòng "chỉ_số<TAB>dạng dạng ...", mỗi dạng = số ký tự cắt khỏi cuối nguyên thể + phần đuôi mới
# (ví dụ книга + "1и" = книги); dạng bắt đầu bằng "=" là viết đầy đủ.
import json, sys, gzip, collections, os
import pymorphy3
morph = pymorphy3.MorphAnalyzer()
d = json.load(open(sys.argv[1]))
outdir = sys.argv[2]
lemmas = [x['lemma'] for x in d]
idx = {l: i for i, l in enumerate(lemmas)}
N = lambda s: s.replace('ё', 'е')
by = collections.defaultdict(set)
formof = {}   # lemma idx (no meaning) -> base lemma idx
kind = {}     # idx -> Name/Surn/Patr/Geox/Orgn
for i, l in enumerate(lemmas):
    parses = morph.parse(l)
    for p in parses[:3]:
        if N(p.normal_form) != l: continue
        for f in p.lexeme:
            w = N(f.word)
            if w != l and w not in idx:
                by[i].add(w)
    for p in parses[:2]:
        if N(p.normal_form) == l:
            for g in ('Name','Surn','Patr','Geox','Orgn'):
                if g in p.tag and i not in kind: kind[i] = g
    if not d[i]['meaning'] and i not in kind:
        p = parses[0]
        nf = N(p.normal_form)
        if nf != l and nf in idx and d[idx[nf]]['meaning'] and p.score >= 0.3:
            formof[i] = idx[nf]
def enc(lemma, w):
    p = 0
    while p < min(len(lemma), len(w)) and lemma[p] == w[p]: p += 1
    k = len(lemma) - p
    return (str(k) + w[p:]) if k < 10 else ('=' + w)
lines = []
for i in sorted(by):
    lines.append(str(i) + '\t' + ' '.join(sorted(enc(lemmas[i], w) for w in by[i])))
s = '\n'.join(lines)
os.makedirs(outdir, exist_ok=True)
open(os.path.join(outdir, 'ru_forms.txt'), 'w').write(s)
meta = {'formOf': formof, 'kind': kind}
open(os.path.join(outdir, 'ru_meta.json'), 'w').write(json.dumps(meta, separators=(',',':')))
print('forms lemmas', len(by), 'formOf', len(formof), 'kind', len(kind))
print('forms MB', len(s.encode())/1e6, 'gz', len(gzip.compress(s.encode()))/1e6)
print(lines[:3])
print('sample formOf', [(lemmas[a], lemmas[b]) for a,b in list(formof.items())[:15]])
