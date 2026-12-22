# Assemble site/data/topics.json and site/data/tafsir/<juz>.json from topics/<id>.json + tafsir/*.json
import json, os, sys
B = os.path.dirname(os.path.abspath(__file__))
Q = json.load(open(f'{B}/site/data/quran.json', encoding='utf-8'))
SA = json.load(open(f'{B}/tafsir/saadi.json', encoding='utf-8'))
IK = json.load(open(f'{B}/tafsir/ibnkathir.json', encoding='utf-8'))
TOPICS = [
    ('rizq', 'الرزق والتوكل', 'الرزق بأنواعه، والسعي، والتوكل على الله، والقناعة والإنفاق والشكر.'),
    ('sabr', 'الصبر والابتلاء', 'الابتلاء وحكمته، وصبر الأنبياء، والفرج بعد الشدة، والرضا بالقضاء.'),
    ('tawba', 'التوبة والذنوب', 'مغفرة الله ورحمته، والاستغفار، وأثر الذنوب على القلب، والرجوع بعد الزلة.'),
    ('usra', 'الأسرة والذرية', 'الزوجان، وبر الوالدين، والذرية وتربيتها والدعاء لها، وصلة الرحم.'),
]
starts = [tuple(x) for x in Q['j']]  # juz starts [s,a]
def juz(s, a):
    j = 0
    for i, st in enumerate(starts):
        if (s, a) >= st: j = i + 1
    return j
def root(T, k):
    seen = 0
    while isinstance(T.get(k), str) and T[k].startswith('@') and seen < 50:
        k = T[k][1:]; seen += 1
    return k

out = {'topics': [], 'ayat': {}}
files = {}
for tid, name, desc in TOPICS:
    p = f'{B}/topics/{tid}.json'
    if not os.path.exists(p):
        print('missing', p); continue
    d = json.load(open(p, encoding='utf-8'))
    rows = []
    for k, note in d['ayat']:
        s, a = map(int, k.split(':'))
        assert 1 <= s <= 114 and 1 <= a <= len(Q['s'][s - 1][1]), k
        rows.append([k, note])
    rows.sort(key=lambda r: tuple(map(int, r[0].split(':'))))
    out['topics'].append({'id': tid, 'name': name, 'desc': desc})
    out['ayat'][tid] = rows
    for k, _ in rows:
        s, a = map(int, k.split(':'))
        f = files.setdefault(juz(s, a), {})
        e = f.setdefault(k, {})
        for key, T in (('sa', SA), ('ik', IK)):
            r = root(T, k)
            if r == k:
                e[key] = T[k]
            else:
                e[key] = '@' + r
                rs, ra = map(int, r.split(':'))
                # make the pointer resolvable inside this file
                g = f.setdefault(r, {})
                if key not in g or g[key].startswith('@'):
                    g[key] = T[r]
os.makedirs(f'{B}/site/data/tafsir', exist_ok=True)
for fn in os.listdir(f'{B}/site/data/tafsir'):
    os.remove(f'{B}/site/data/tafsir/{fn}')
tot = 0
for j, f in sorted(files.items()):
    s = json.dumps(f, ensure_ascii=False, separators=(',', ':'))
    open(f'{B}/site/data/tafsir/{j}.json', 'w', encoding='utf-8').write(s); tot += len(s.encode())
json.dump(out, open(f'{B}/site/data/topics.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print({t: len(v) for t, v in out['ayat'].items()}, 'tafsir files', len(files), 'bytes', tot)
