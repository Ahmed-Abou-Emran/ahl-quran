# Update one topic in data/topics.json and add its tafsir to data/tafsir/<juz>.json.
# usage: python3 -I build_topics.py <repo or site dir> <topic.json> <saadi.json> <ibnkathir.json>
#   topic.json: {"id","ayat":[["s:a","note","zt"?],…]} sorted in mushaf order
#   saadi/ibnkathir.json: {"s:a": text | "@s:a0"} (quran.com API v4 resources 91 and 14, cleaned, one key per ayah)
# Texts already in data/tafsir win over the fetched ones: some were realigned by hand. FIX holds this topic's own realignments.
import json, os, sys
SITE, TOPIC, SAF, IKF = sys.argv[1:5]
load = lambda p: json.load(open(p, encoding='utf-8'))
def save(p, d): open(p, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
META = {'usra': dict(name='قرّة أعين', desc='الزواج والمودّة وحسن العشرة، وبرّ الوالدين وصلة الرحم، وتربية الأولاد والدعاء لهم.',
                     parts=[['z', 'الزواج'], ['u', 'الأسرة'], ['t', 'التربية']])}
# the source's own text at these keys only repeats the ayah; the next ayah's text explains both
FIX = {('sa', '11:72'): '@11:73', ('sa', '26:88'): '@26:89', ('ik', '12:97'): '@12:98', ('ik', '15:55'): '@15:56', ('ik', '80:34'): '@80:35'}
Q = load(f'{SITE}/data/quran.json'); T = load(f'{SITE}/data/topics.json'); d = load(TOPIC)
starts = [tuple(x) for x in Q['j']]
key = lambda k: tuple(map(int, k.split(':')))
juz = lambda k: sum(key(k) >= st for st in starts)
F = {j: load(f'{SITE}/data/tafsir/{j}.json') for j in range(1, 31)}
SRC = {'sa': load(SAF), 'ik': load(IKF)}
for j, f in F.items():
    for k, e in f.items():
        for s, v in e.items(): SRC[s][k] = v
for (s, k), v in FIX.items(): SRC[s][k] = v
def root(s, k):
    n = 0
    while SRC[s].get(k, '').startswith('@') and n < 50: k = SRC[s][k][1:]; n += 1
    return k
rows = d['ayat']; assert [key(r[0]) for r in rows] == sorted({key(r[0]) for r in rows})
for r in rows:
    k = r[0]; s, a = key(k); assert 1 <= a <= len(Q['s'][s - 1][1]), k
    for src in ('sa', 'ik'):
        if k not in SRC[src]: continue
        m = root(src, k); F[juz(k)].setdefault(k, {})[src] = SRC[src][k] if m == k else '@' + m
        # the page looks a pointer up in the file of the juz it points into
        if m != k: F[juz(m)].setdefault(m, {})[src] = SRC[src][m]
for t in T['topics']:
    if t['id'] == d['id']: t.update(META[d['id']])
T['ayat'][d['id']] = rows
save(f'{SITE}/data/topics.json', T)
for j, f in F.items(): save(f'{SITE}/data/tafsir/{j}.json', f)
print(d['id'], len(rows), 'ayat · tafsir', round(sum(os.path.getsize(f'{SITE}/data/tafsir/{j}.json') for j in F) / 1048576, 2), 'MB')
