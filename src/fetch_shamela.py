# Save Shamela reader pages: python3 -I fetch.py <bookId> <from> <to>   -> qa/raw_shamela/<bookId>/NNNN.html
# At most one request a second, retries with backoff, pages already saved are not asked for again.
import sys, os, time, urllib.request
bid, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'raw_shamela', bid); os.makedirs(d, exist_ok=True)
got = 0
for n in range(a, b + 1):
    f = os.path.join(d, '%04d.html' % n)
    if os.path.exists(f): continue
    for k in range(6):
        time.sleep(1.1 if not k else 5 * 2 ** k)
        try:
            r = urllib.request.urlopen(urllib.request.Request('https://shamela.ws/book/%s/%d' % (bid, n), headers={'User-Agent': 'Mozilla/5.0'}), timeout=40)
            t = r.read().decode('utf-8')
            if 'class="nass"' not in t: raise ValueError('no text')
            open(f, 'w', encoding='utf-8').write(t); got += 1; break
        except Exception as e: print(n, e, file=sys.stderr)
    else: sys.exit('gave up at %d' % n)
print(bid, a, b, 'fetched', got)
