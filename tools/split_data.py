# Tách file dữ liệu lớn thành: data/<lang>/index.json (nhỏ, tải ngay) + data/<lang>/mNNN.json (phần nghĩa, tải khi cần)
# Cách chạy (từ thư mục gốc repo):  python3 tools/split_data.py
import json, os, gzip
SOURCES = {
    'ru': 'russian_learning_data(5).json',
    'en': 'data/en_learning_data.json',
    'zh': 'data/zh_learning_data.json',
}
TARGET = 400_000          # ~400 KB mỗi phần (chưa nén)
EXTRA = {'zh': ['py', 'hv', 'hsk', 'trad', 'src']}
for lang, src in SOURCES.items():
    data = json.load(open(src, encoding='utf-8'))
    out = os.path.join('data', lang)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.startswith('m') and f.endswith('.json'): os.remove(os.path.join(out, f))
    shards, cur, size, starts, sizes = [], [], 0, [0], []
    for i, x in enumerate(data):
        m = x.get('meaning')
        cur.append(m); size += len((m or '').encode()) + 3
        if size >= TARGET:
            shards.append(cur); sizes.append(size); cur, size = [], 0; starts.append(i + 1)
    if cur: shards.append(cur); sizes.append(size)
    else: starts.pop()
    for k, sh in enumerate(shards):
        with open(os.path.join(out, f'm{k:03d}.json'), 'w', encoding='utf-8') as fh:
            json.dump(sh, fh, ensure_ascii=False, separators=(',', ':'))
    idx = {
        'lemma': [x['lemma'] for x in data],
        'ipm': [x.get('ipm', 0) for x in data],
        'hm': ''.join('1' if x.get('meaning') else '0' for x in data),
        'shards': starts, 'shardBytes': sizes,
    }
    for f in EXTRA.get(lang, []):
        col = [x.get(f, '') for x in data]
        if f == 'hsk':   # "HSK3.0: 1 · HSK2.0: 2" -> "1/2" (web tự ghép lại chữ)
            import re
            def comp(h):
                if not h: return ''
                n = re.search(r'HSK3\.0: ([\d-]+)', h); o = re.search(r'HSK2\.0: (\d+)', h)
                return (n.group(1) if n else '') + '/' + (o.group(1) if o else '')
            col = [comp(h) for h in col]
        idx[f] = col
    idx['ipm'] = [round(v) if v >= 10 else round(v, 1) for v in idx['ipm']]
    s = json.dumps(idx, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(out, 'index.json'), 'w', encoding='utf-8').write(s)
    print(lang, 'shards', len(shards), 'index KB', len(s.encode()) // 1000, 'gz KB', len(gzip.compress(s.encode())) // 1000,
          'first shard items', starts[1] if len(starts) > 1 else len(data),
          'shard0 gz KB', len(gzip.compress(json.dumps(shards[0], ensure_ascii=False).encode())) // 1000)
