# Parse saved Shamela reader pages (raw/<book>/NNNN.html) into readings.
# usage: python3 -I parse.py <shamela_dir> <out_dir> [key,key…]
# With keys, only those books are parsed (their raw pages are the only ones needed) and their books.json entries go to
# new_books.json. Topical books need site/data/quran.json next to this file.
import re, html, json, sys, os, glob, hashlib

SH, OUT = sys.argv[1], sys.argv[2]
ONLY = [k for k in (sys.argv[3] if len(sys.argv) > 3 else '').split(',') if k]
os.makedirs(OUT, exist_ok=True)

BOOKS = [
  dict(key='ajurri', id='10531', title='أخلاق أهل القرآن', author='أبو بكر محمد بن الحسين الآجُرّي', died=360,
       edition='تحقيق: الشيخ محمد عمرو عبد اللطيف، بإشراف المكتب السلفي لتحقيق التراث. دار الكتب العلمية، بيروت، الطبعة الثالثة ١٤٢٤هـ',
       note='يروي الآجري الأحاديث والآثار بأسانيده، وفيها الصحيح والضعيف. حيث علّق المحقق أو معدّ الكتاب للشاملة على درجة رواية ظهر تعليقه في الحواشي تحت القراءة؛ وما لم يُحكم عليه هنا فلا يُنسب إلى النبي ﷺ جزمًا قبل التثبّت من درجته.',
       skip=['ملحق بهذا الكتاب']),
  dict(key='tibyan', id='1969', title='التبيان في آداب حملة القرآن', author='أبو زكريا يحيى بن شرف النووي', died=676,
       edition='حققه وعلّق عليه: محمد الحجار. دار ابن حزم، بيروت، الطبعة الثالثة ١٤١٤هـ',
       note='يذكر النووي الأحاديث بلا أسانيد ويعزوها غالبًا إلى مخرّجيها (رواه البخاري، رواه مسلم...) وينبّه أحيانًا على درجتها.',
       skip=['الباب العاشر في ضبط الأسماء واللغات المذكورة في الكتاب على ترتيب وقوعها',
             # editor's additions (quotes Ibn al-Jawzi from a 1977 print and al-Suyuti's Itqan) and his closing word
             'الفوائد المزيدة على الكتاب', 'كلمة الختام'],
       # page 1 is the editor's (al-Hajjar's) own introduction, signed by him; the author's text starts on page 2
       drop_pids=[1],
       subheads=True,
       # the author's closing words sit at the end of the skipped glossary page; para 6 is the editor's colophon
       extra=[dict(pid=220, i=2, title='خاتمة الكتاب', depth=0),
              dict(pid=220, i=6, title='', depth=0, skip=True)]),
  dict(key='ibnkathir', id='22800', title='فضائل القرآن', author='أبو الفداء إسماعيل بن عمر بن كثير', died=774,
       edition='تحقيق: أبي إسحاق الحويني. مكتبة ابن تيمية، القاهرة، الطبعة الأولى ١٤١٦هـ',
       note='جرى ابن كثير فيه على كتاب فضائل القرآن من صحيح البخاري: يذكر الباب وحديثه ثم يشرحه ويخرّجه. حواشي المحقق تحت كل قراءة، وكثير منها فروق بين النسخ الخطية.',
       skip=['المقدمات', 'الفهارس'],
       wrappers=['كتاب فضائل القرآن'],
       # page 1 is Shamela's book card (author, publisher, edition), not text
       drop_pids=[1],
       # Bukhari chapters that Shamela's table of contents folds into a neighbour
       extra=[dict(pid=21, i=0, title='كيف نزول الوحي وأول ما نزل', depth=1),
              dict(pid=39, i=0, title='نزل القرآن بلسان قريش والعرب', depth=1),
              dict(pid=41, i=1, title='فائدة جليلة حسنة', depth=1),
              dict(pid=82, i=1, title='أنزل القرآن على سبعة أحرف', depth=1)]),
]

# --- topical readings («من كتب العلماء»): chosen chapters of whole books, fetched by page range ------------------------
# Only the pages of the chosen chapters are saved (fetch.sh BOOK FROM TO), up to the page where the next chapter starts.
# `topics` maps a chapter's Shamela TOC label to the wird topic of its readings; every other chapter is skipped.
# `flat_toc` keeps only the chapters (depth 0) as headings: their sub-headings are the editor's, and splitting a chapter
# at ~1100 words gives readings of the right length. `extra` adds a heading inside a chapter (with skip=True it opens
# a stretch that is left out); `skip_nodes` leaves out only the span a heading opens, not the headings under it.
# `parts`: the part of «قرّة أعين» a reading belongs to (z marriage, u family, t upbringing), one string or one per chapter.
RIYAD = {   # TOC label -> (title without the chapter number, part)
    '٣٣ - باب ملاطفة اليتيم والبنات وسائر الضعفة والمساكين والمنكسرين والإحسان إليهم والشفقة عليهم والتواضع معهم وخفض الجناح لهم': ('باب ملاطفة اليتيم والبنات وسائر الضعفة والمساكين والمنكسرين والإحسان إليهم والشفقة عليهم والتواضع معهم وخفض الجناح لهم', 'u'),
    '٣٤ - باب الوصية بالنساء': ('باب الوصية بالنساء', 'z'),
    '٣٥ - باب حق الزوج على المرأة': ('باب حق الزوج على المرأة', 'z'),
    '٣٦ - باب النفقة على العيال': ('باب النفقة على العيال', 'u'),
    '٣٨ - باب وجوب أمره أهله وأولاده المميزين وسائر من في رعيته بطاعة الله تعالى ونهيهم عن المخالفة وتأديبهم ومنعهم من ارتكاب منهي عنه': ('باب وجوب أمره أهله وأولاده المميزين وسائر من في رعيته بطاعة الله تعالى ونهيهم عن المخالفة وتأديبهم ومنعهم من ارتكاب منهي عنه', 't'),
    '٤٠ - باب بر الوالدين وصلة الأرحام': ('باب بر الوالدين وصلة الأرحام', 'u'),
    '٤١ - باب تحريم العقوق وقطيعة الرحم': ('باب تحريم العقوق وقطيعة الرحم', 'u'),
    '٤٢ - باب فضل بر أصدقاء الأب والأم والأقارب والزوجة وسائر من يندب إكرامه': ('باب فضل بر أصدقاء الأب والأم والأقارب والزوجة وسائر من يندب إكرامه', 'u'),
}
ZAD = {   # TOC label -> title as printed
    'فصل في هديه في النكاح ومعاشرته أهله': 'فصل في هديه في النكاح - صلى الله عليه وسلم - ومعاشرته أهله',
    'فصل في حكمه - صلى الله عليه وسلم - في الكفاءة في النكاح': 'فصل في حكمه - صلى الله عليه وسلم - في الكفاءة في النكاح',
    'فصل في قضائه - صلى الله عليه وسلم - في الصداق بما قل وكثر، وقضائه بصحة النكاح على ما مع الزوج من القرآن': 'فصل في قضائه - صلى الله عليه وسلم - في الصداق بما قلّ وكثر، وقضائه بصحة النكاح على ما مع الزوج من القرآن',
}
TOPICAL = [
  dict(key='jami', id='4268', title='جامع العلوم والحكم', author='زين الدين أبو الفرج عبد الرحمن بن أحمد بن رجب الحنبلي', died=795,
       edition='تحقيق: شعيب الأرناؤوط وإبراهيم باجس. مؤسسة الرسالة، بيروت، الطبعة السابعة ١٤١٧هـ',
       note='شرح ابن رجب فيه الأربعين النووية وزاد عليها. يخرّج الأحاديث ويبيّن درجتها في الغالب، وتخريج المحققَين وأحكامهما في الحواشي تحت كل قراءة.',
       skip=[], flat_toc=True,
       topics={'الحديث الثامن عشر': 'tawba', 'الحديث التاسع عشر': 'rizq',
               'الحديث الثاني والأربعون': 'tawba', 'الحديث التاسع والأربعون': 'rizq'},
       # of the eighteenth hadith only the commentary on «وأتبع السيئة الحسنة تمحها» is taken, up to where Ibn Rajab
       # turns to the two juristic questions (do good deeds expiate major sins; must one repent of minor ones)
       skip_nodes=['الحديث الثامن عشر'],
       titles={'الحديث الثامن عشر': 'الحديث الثامن عشر: «اتق الله حيثما كنت»',
               'الحديث التاسع عشر': 'الحديث التاسع عشر: «احفظ الله يحفظك»',
               'الحديث الثاني والأربعون': 'الحديث الثاني والأربعون: «يا ابن آدم إنك ما دعوتني ورجوتني غفرت لك»',
               'الحديث التاسع والأربعون': 'الحديث التاسع والأربعون: «لو أنكم توكلون على الله حق توكله»'},
       extra=[dict(pid=405, i=4, title='«وأتبع السيئة الحسنة تمحها»', depth=1),
              dict(pid=419, i=3, title='', depth=1, skip=True),
              # Ibn Rajab's note that al-Nawawi's forty-two end here, and that he adds eight more
              dict(pid=935, i=5, title='', depth=1, skip=True)]),
  dict(key='uddah', id='252', title='عدة الصابرين وذخيرة الشاكرين', author='أبو عبد الله محمد بن أبي بكر ابن قيم الجوزية', died=751,
       edition='تحقيق: إسماعيل بن غازي مرحبا. دار عطاءات العلم، الرياض - دار ابن حزم، بيروت، الطبعة الرابعة ١٤٤٠هـ',
       note='يسوق ابن القيم الآيات والأحاديث والآثار في الصبر ويعزوها غالبًا، وتخريج المحقق وأحكامه وفروق النسخ في الحواشي تحت كل قراءة.',
       skip=[], flat_toc=True,
       topics={t: 'sabr' for t in (
           'الباب الثاني في حقيقة الصبر وكلام الناس فيه',
           'الباب الثاني عشر في الأسباب التي تعين على الصبر',
           'الباب الثالث عشر في بيان أن الإنسان لا يستغني عن الصبر في حال من الأحوال',
           'الباب الرابع عشر في بيان أشق الصبر على النفوس',
           'الباب الخامس عشر في ذكر ما ورد في الصبر من نصوص الكتاب العزيز',
           'الباب التاسع عشر في أن الصبر نصف الإيمان وأن الإيمان نصفان: نصف صبر، ونصف شكر',
           'الباب الخامس والعشرون في بيان الأمور المضادة للصبر والمنافية له والقادحة فيه')}),
  dict(key='tuhfa', id='229', title='تحفة المودود بأحكام المولود', author='أبو عبد الله محمد بن أبي بكر ابن قيم الجوزية', died=751,
       edition='تحقيق: عثمان بن جمعة ضميرية. دار عطاءات العلم، الرياض - دار ابن حزم، بيروت، الطبعة الرابعة ١٤٤٠هـ',
       note='أُخذت من الكتاب أبوابه في الولد وتربيته، وتُركت أبواب الأحكام الفقهية (العقيقة والتسمية والختان وغيرها). تخريج المحقق وأحكامه في الحواشي تحت كل قراءة.',
       skip=[], flat_toc=True,
       topics={t: 'usra' for t in (
           'الباب الأول في استحباب طلب الولد',
           'الباب الثاني في كراهة تسخط البنات',
           'الباب الثالث في استحباب بشارة من ولد له ولد وتهنئته',
           'الباب الخامس عشر: وجوب تأديب الأولاد وتعليمهم والعدل بينهم',
           'الباب السادس عشر: فصول نافعة في تربية الأطفال')},
       parts='t',
       # the long philological argument over «ذلك أدنى ألا تعولوا» (al-Shafi'i's reading against the majority's)
       extra=[dict(pid=69, i=4, title='', depth=1, skip=True)]),
  # «قرّة أعين»: the short chapters of Riyad al-Salihin on the home. Shamela gives every hadith its own page, so several
  # pages carry one printed page number.
  dict(key='riyad', id='2348', title='رياض الصالحين', author='أبو زكريا يحيى بن شرف النووي', died=676,
       edition='تعليق وتحقيق: ماهر ياسين الفحل. دار ابن كثير، دمشق - بيروت، الطبعة الأولى ١٤٢٨هـ',
       note='أُخذت من الكتاب أبوابه في الزوجين والعيال والوالدين والأرحام واليتامى. يفتتح النووي الباب بالآيات ثم يسوق الأحاديث ويعزوها إلى مخرّجيها، وتخريج المحقق وأحكامه في الحواشي تحت كل قراءة.',
       skip=[], nested=True,
       topics={t: 'usra' for t in RIYAD}, parts={t: p for t, (_, p) in RIYAD.items()}, titles={t: n for t, (n, _) in RIYAD.items()},
       # a paragraph that Shamela breaks in the middle of a sentence, inside one page: joined to the one before it
       glue=[(333, 1), (360, 1), (396, 2), (404, 1)],
       # Shamela's mark of page 120 reads ⦗١٠٧⦘, between pages 119 and 121
       marks={376: ('⦗١٠٧⦘', '⦗١٢٠⦘'), 315: ('\u200d', '')},   # and an invisible joiner inside «القائم»
       pnums={377: 120}),   # its page number follows from the same slip
  dict(key='zad', id='197', title='زاد المعاد في هدي خير العباد', author='أبو عبد الله محمد بن أبي بكر ابن قيم الجوزية', died=751,
       edition='تحقيق: محمد أجمل الإصلاحي (ج ١)، وعلي بن محمد العمران ومحمد عزير شمس (ج ٥). دار عطاءات العلم، الرياض - دار ابن حزم، بيروت، الطبعة الثالثة ١٤٤٠هـ',
       note='أُخذت من الكتاب ثلاثة فصول: هديه ﷺ مع أهله، واعتبار الدين في اختيار الزوج، وتيسير المهر. وتُرك من فصل الكفاءة ما بعد قول المؤلف فيها من خلاف الفقهاء. تخريج المحققين وأحكامهم وفروق النسخ في الحواشي تحت كل قراءة.',
       skip=[],
       topics={t: 'usra' for t in ZAD}, parts='z', titles=ZAD,
       # the chapters sit below the book's big divisions: `nested` takes them as chapters wherever they are in the TOC,
       # `place` gives the paragraph where the heading on a page stands (it is printed on two or three lines)
       nested=True, place={300: 2, 305: 3, 3082: 3, 3087: 1, 3108: 2, 3114: 0},
       glue=[(300, 3), (3082, 4), (3108, 3), (3108, 4)],
       # sentences that run over the page but that the general rules leave cut (a reference or two words on the next page)
       joins=[3083, 3109],
       # the schools' disagreement over what counts in kafa'a, up to the end of the chapter
       extra=[dict(pid=3085, i=1, title='', depth=3, skip=True)]),
]
BOOKS += TOPICAL
if ONLY:
    assert set(ONLY) <= {B['key'] for B in BOOKS}, ONLY
    BOOKS = [B for B in BOOKS if B['key'] in ONLY]

# The topical books' editions print verse numbers inside the Qur'an quotations («مَخْرَجًا (٢) وَيَرْزُقْهُ»), which
# would be read as footnote markers and cut the quotation in pieces; al-Uddah's also prints the Qur'an as plain text in
# ﴿…﴾. Each quotation becomes one {…} run without its verse numbers, as the reader and the verse picker expect.
# A «(n)» in it stays only when it is a footnote of the page, is not one of the verses that the reference after the
# quotation names, and does not follow the last word of a verse n of the mushaf
# («﴿وَجَعَلْنَا مِنْهُمْ (١) أَئِمَّةً … (٢٤)﴾ [السجدة: ٢٤]» keeps its note 1; «مَخْرَجًا (٢) وَيَرْزُقْهُ» loses its verse number).
VNUM = re.compile(r'\s*\(([٠-٩]+)\)')
VREF = re.compile(r'\s*\[[^\[\]]*:\s*[٠-٩][^\[\]]*\]')
def _endkey(w): return norm(w).replace('ا', '').replace(' ', '')
VERSE_END = {}   # verse number -> last words of the verses with that number (the mushaf's spelling, alifs dropped)
def _verse_ends():
    qf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site', 'data', 'quran.json')
    for sura in json.load(open(qf, encoding='utf-8'))['s']:
        for n, v in enumerate(sura[1], 1):
            w = [x for x in (_endkey(y) for y in v.split()) if x]
            if w: VERSE_END.setdefault(n, set()).add(w[-1])
def verse_number(n, before):
    if not VERSE_END: _verse_ends()
    w = [x for x in (_endkey(y) for y in before.split()[-3:]) if x]
    return bool(w) and w[-1] in VERSE_END.get(n, ())
def quran_runs(p, notes):
    full = ''.join(t for c, t in p)
    if not re.search('[{}﴿﴾]', full): return p
    owner = []
    for k, (c, t) in enumerate(p): owner += [k] * len(t)
    spans, a = [], None   # (start, end, opened here, closed here); a quotation may run in from or out to another page
    for j, ch in enumerate(full):
        if ch in '{﴿' and a is None: a = j
        elif ch in '}﴾':
            spans.append((0 if a is None else a, j + 1, a is not None, True)); a = None
    if a is not None: spans.append((a, len(full), True, False))
    out, pos = [], 0
    def put(c, t):
        if out and out[-1][0] == c: out[-1][1] += t
        else: out.append([c, t])
    for a, b, opened, closed in spans:
        for j in range(pos, a): put(p[owner[j]][0], full[j])
        ref = VREF.match(full, b)
        nums = [to_int(x) for x in re.findall('[٠-٩]+', ref.group(0).split(':', 1)[1])] if ref else []
        verses = set(range(min(nums), max(nums) + 1)) if nums else set()
        seg = full[a:b]
        def keep(m):
            n = to_int(m.group(1))
            return m.group(0) if n in notes and n not in verses and not verse_number(n, seg[:m.start()]) else ''
        inner = VNUM.sub(keep, seg).replace('﴿', '{').replace('﴾', '}')
        put('q', inner); pos = b
    for j in range(pos, len(full)): put(p[owner[j]][0], full[j])
    return out

AR_DIG = '٠١٢٣٤٥٦٧٨٩'
def to_int(s):
    return int(''.join(str(AR_DIG.index(c)) if c in AR_DIG else c for c in s))

HARAKAT = re.compile(r'[ؐ-ًؚ-ٰٟۖ-ۭـ]')
def norm(s):
    s = HARAKAT.sub('', s)
    s = re.sub('[إأآٱ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    s = re.sub(r'[^ء-ي0-9]+', ' ', s)
    return s.strip()

KW = r'(القران|الكتاب|ايات|يتلون|تلاوته|رتل|يتدبرون|تدبر|الذكر|اقرا|قرانا|تنزيل|انزلنا|احسن الحديث)'
CLS = {'c3': 'q', 'c4': 'r', 'c1': 'h', 'c2': 'h', 'c5': 'n'}

def runs_of(phtml):
    """paragraph inner html -> list of [cls, text]"""
    phtml = re.sub(r'<a href="#p\d+" class="btn_tag.*?</a>', '', phtml, flags=re.S)
    phtml = re.sub(r'<span[^>]*class="anchor"[^>]*></span>', '', phtml)
    phtml = re.sub(r'<br\s*/?>', '\n', phtml)
    out = []
    pos = 0
    for m in re.finditer(r'<span class="(c\d)">(.*?)</span>', phtml, re.S):
        if m.start() > pos: out.append(['', phtml[pos:m.start()]])
        out.append([CLS.get(m.group(1), ''), m.group(2)])
        pos = m.end()
    out.append(['', phtml[pos:]])
    res = []
    for c, t in out:
        t = html.unescape(re.sub(r'<[^>]+>', '', t))
        t = re.sub(r'[ \t]+', ' ', t)
        if not t: continue
        if res and res[-1][0] == c: res[-1][1] += t
        else: res.append([c, t])
    return res

NOTE_START = re.compile(r'^(?:\(([٠-٩]{1,2})\)|([٠-٩]{1,2})(?=\s)|"([٠-٩]{1,2})-\3")\s*(?:[-–]\s*)?(.*)$')
WARN = []

def parse_hamesh(raw):
    """hamesh html -> (notes {n: text}, leading continuation lines of the previous page's last note)"""
    txt = html.unescape(re.sub(r'<br\s*/?>', '\n', raw))
    txt = re.sub(r'<[^>]+>', '', txt)
    lines = [l.strip() for l in txt.split('\n')]
    # a note that runs on inside a line: «... اه - مختار (٣) ورجل ثبت ...» (التبيان p.6)
    out = []
    for l in lines:
        out.extend(x.strip() for x in re.split(r'(?<=اه - مختار)\s+(?=\([٠-٩]{1,2}\)\s)', l))
    notes, cont, cur = {}, [], None
    for line in out:
        if not line or line == '(*)': continue
        m = NOTE_START.match(line)
        n = to_int(m.group(1) or m.group(2) or m.group(3)) if m else None
        if n is not None and (cur is None or n == cur + 1 or (n > cur and n not in notes and n <= cur + 2)):
            if cur is not None and n != cur + 1: WARN.append('note gap %s->%s: %s' % (cur, n, line[:40]))
            cur = n; notes[cur] = m.group(4)
        elif cur is not None:
            notes[cur] += '\n' + line
        else:
            cont.append(line)
    return notes, cont

def parse_page(path):
    t = open(path, encoding='utf-8').read()
    m = re.search(r'<div class="nass" data-page-id="(\d+)" data-page-num="(\d+)">(.*?)</div>\s*<div id="appended_pages"', t, re.S)
    if not m: return None
    pid, pnum, body = int(m.group(1)), int(m.group(2)), m.group(3)
    notes, cont = {}, []
    hm = re.search(r'<p class="hamesh">(.*?)</p>', body, re.S)
    if hm:
        body = body[:hm.start()]
        notes, cont = parse_hamesh(hm.group(1))
    body = re.sub(r'<hr\s*/?>', '', body)
    paras = [runs_of(p) for p in re.findall(r'<p[^>]*>(.*?)</p>', body, re.S)]
    paras = [p for p in paras if ''.join(x[1] for x in p).strip()]
    for p in paras:   # trim paragraph edges
        p[0][1] = p[0][1].lstrip(); p[-1][1] = p[-1][1].rstrip()
        p[:] = [r for r in p if r[1]]
    # TOC from the side nav
    toc = []
    nav = re.search(r'<aside class="s-nav".*?<ul>(.*)</ul>\s*</aside>', t, re.S)
    if nav:
        depth = 0
        for tok in re.finditer(r'<ul>|</ul>|<a [^>]*href="https://shamela.ws/book/\d+/(\d+)[^"]*"[^>]*>(.*?)</a>', nav.group(1), re.S):
            s = tok.group(0)
            if s == '<ul>': depth += 1
            elif s == '</ul>': depth -= 1
            else: toc.append((depth, int(tok.group(1)), html.unescape(re.sub('<[^>]+>', '', tok.group(2))).strip()))
    return dict(pid=pid, pnum=pnum, paras=paras, notes=notes, cont=cont, toc=toc)

AR = 'ء-ي' + 'ً-ٰٟ'   # letters + harakat
MARK = re.compile(r'\(([٠-٩]{1,2})\)|(?<![٠-٩0-9/])([٠-٩]{1,2})(?![٠-٩0-9/])')
REF = re.compile(r'\[[^\[\]]*:\s*[٠-٩][^\[\]]*\]|⦗[^⦘]*⦘')
def mark_notes(paras, notes, log=None):
    """turn inline footnote numbers into ['f', n] runs when n is a footnote on that page.
    Works on the paragraph's whole text, so a marker right after a quoted span («"كذبه"١») is found too."""
    if not notes: return paras
    out = []
    for p in paras:
        full = ''.join(t for c, t in p)
        owner = []
        for k, (c, t) in enumerate(p): owner += [k] * len(t)
        masked = [False] * len(full)
        for m in REF.finditer(full):
            for j in range(m.start(), m.end()): masked[j] = True
        cuts = []
        for m in MARK.finditer(full):
            n = to_int(m.group(1) or m.group(2))
            if n not in notes or masked[m.start()]: continue
            cls = p[owner[m.start()]][0]
            before, after = full[:m.start()], full[m.end():]
            if m.group(2):
                # «٨٩ - حدثنا»: hadith/list numbering at the start of a paragraph or line
                if re.search(r'(^|\n)[\s*،,]*$', before) and re.match(r'\s*[-–]', after): continue
                # «٢٨-٢٩», «٢ /»: number ranges and references
                if re.match(r'\s*[-–/]\s*[٠-٩]', after) or re.search(r'[٠-٩]\s*[-–/،,]\s*$', before): continue
                # inside a Qur'an quotation only a glued marker counts («-باعد٢-»); «مُطَهَّرَةً ٢ فِيهَا» is a verse number
                if cls == 'q' and not re.search('[%s]$' % AR, before): continue
            if log is not None and m.group(2) and re.search(r'\s$', before): log.append((n, full[max(0, m.start() - 30):m.end() + 15]))
            cuts.append((m.start(), m.end(), n))
        if not cuts:
            out.append(p); continue
        np_ = []
        pos = 0
        def emit(a, b):
            k = owner[a]
            while a < b:
                c = p[owner[a]][0]
                e = a
                while e < b and owner[e] == owner[a]: e += 1
                if np_ and np_[-1][0] == c: np_[-1][1] += full[a:e]
                else: np_.append([c, full[a:e]])
                a = e
        for a, b, n in cuts:
            if a > pos: emit(pos, a)
            np_.append(['f', n]); pos = b
        if pos < len(full): emit(pos, len(full))
        out.append(np_)
    return out

PAGE_MARK = re.compile(r'⦗[٠-٩]+⦘')
def words(p):   # inline page marks are not words
    return sum(len(PAGE_MARK.sub(' ', t).split()) for c, t in p if c != 'f')

def plain(p):
    return ''.join(t for c, t in p if c != 'f')

# where a long chapter may be cut: before a new unit, or after a finished sentence
HADITH_NO = re.compile(r'^\s*[٠-٩]+\s*[-–]')
UNIT = re.compile(r'^\s*(?:\[?فصل\]?|الحديث\s|"?حديث آخر|قلت:|فائدة|تنبيه|(?:ثم\s+)?قال البخار|قال محمد بن الحسين)')
END = re.compile(r'[.:؟!»"\)\]\}]\s*$')
def cut_score(prev, cur):
    """0 = don't cut between prev and cur, 1 = sentence end, 2 = start of a unit"""
    a, b = plain(prev['runs']), plain(cur['runs'])
    if HADITH_NO.match(b) or (UNIT.match(b) and END.search(a)): return 2
    if prev['pids'][-1] != cur['pid'] and not END.search(a): return 0
    if re.search(r'[.؟!]\s*["»\)\]]?\s*$', a): return 1
    return 0

# --- page breaks that cut a sentence -------------------------------------------------------------------------------
# Shamela starts a new paragraph at every printed page, so a sentence (or a Qur'an quotation) that runs over the page
# is cut in two. They are joined back only on clear evidence: a false join is worse than a missed one.
PUNCTUATED = {'ajurri', 'ibnkathir', 'zad'}   # al-Tibyan's edition has almost no punctuation: a missing full stop says nothing
FUNC = set(norm(w) for w in """من في على إلى عن أن إن لا ما قد لم لن حتى ثم أو أم بل الذي التي الذين بن ابن أبي أبو عبد ذو ذي
    كل بعض غير بين عند مع لما إذا لو كان كانت قال قالت يقول تقول فقال وقال فقالت يقال يا و لأن
    لكن ولكن وإن فإن وأن أي إلا أنه أنها وهو وهي ومن وفي وعن ولا وما""".split())
NONSTART = set(norm(w) for w in 'عنه عنها عنهما عنهم له لها لهم رواه أخرجه'.split())
CLOSING = [norm(x) for x in ('والله أعلم', 'والله الموفق', 'الموفق لذلك', 'إن شاء الله', 'والله تعالى أعلم')]
ISNAD = set(norm(w) for w in 'حدثنا أخبرنا وحدثنا وأخبرنا ثنا نا أنبأنا'.split())
OPEN_CLOSE = ['{}', '«»', '()', '[]']
# a new sentence in al-Tibyan's unpunctuated text («… قال | وهذا الذي أنكره …»)
NEWSENT = set(norm(w) for w in 'وعن وقال وفي وروي وروى وروينا وهذا وهذه ولهذا وأما وكذا وقد وكذلك ومنها ومنهم'.split())

def page_break_join(prev, cur, punctuated):
    """why the paragraph `cur` (first on its page) continues `prev` (last on the page before), or None"""
    a, b = plain(prev['runs']).rstrip(), plain(cur['runs']).lstrip()
    if not a or not b or END.search(a): return None
    na, nb = norm(a), norm(b)
    if not na or not nb: return None
    # the next page opens a new unit: a numbered hadith or item, a heading, a fresh isnad, verse lines
    if HADITH_NO.match(b) or re.match(r'^\s*\*?\s*[٠-٩]+\s*[-–]', b) or UNIT.match(b) or b[0] in '[*٠١٢٣٤٥٦٧٨٩': return None
    if nb.startswith('باب') or nb.split()[0] in ISNAD: return None
    if prev.get('sub') or cur.get('sub') or any(na.endswith(x) for x in CLOSING): return None
    # a quotation left open: «{… وَأَنزَلْنَا إِلَيْكُمْ» | «نُورًا مُبِينًا …}»
    for o, c in OPEN_CLOSE:
        if a.count(o) > a.count(c) and b.count(c) > b.count(o) and \
                (o in '{«' or (len(a) - a.rindex(o) < 150 and nb.split()[0] not in NEWSENT)):
            return 'open ' + o
    if words(prev['runs']) <= 5 or words(cur['runs']) <= 5: return None   # a heading on either side
    if re.search(r'[،,؛\-–=]$', a): return 'ends with ' + a[-1]
    if nb.split()[0] in NONSTART: return 'opens with «%s»' % b.split()[0]
    if na.split()[-1] in FUNC and nb.split()[0] not in NEWSENT: return 'ends with «%s»' % a.split()[-1]
    return 'no full stop' if punctuated else None

def ar_num(n): return ''.join(AR_DIG[int(c)] for c in str(n))
JOINS = []
def join_page_breaks(B, flat, heads, pidx):
    """flat paragraphs -> (joined paragraphs, old index -> new index); `heads` are indices where a heading starts"""
    out, remap = [], {}
    for k, p in enumerate(flat):
        prev = out[-1] if out else None
        why = None
        if prev is not None and k not in heads and p['i'] == 0 and prev['last'] \
                and pidx[p['pid']] == pidx[prev['pids'][-1]] + 1:
            why = 'listed' if p['pid'] in B.get('joins', []) else page_break_join(prev, p, B['key'] in PUNCTUATED)
        if not why:
            out.append(dict(p)); remap[k] = len(out) - 1
            continue
        JOINS.append((B['key'], prev['pids'][-1], p['pid'], why, plain(prev['runs'])[-60:], plain(p['runs'])[:60]))
        mark = '⦗%s⦘' % ar_num(p['pnum'])
        runs = [list(r) for r in prev['runs']]
        nxt = [list(r) for r in p['runs']]
        if runs[-1][0] == nxt[0][0] and runs[-1][0] != 'f':   # one run over the break (a Qur'an quotation, a hadith)
            runs[-1][1] = runs[-1][1].rstrip() + ' ' + mark + ' ' + nxt[0][1].lstrip(); nxt = nxt[1:]
        elif runs[-1][0] not in ('f', 'q'):
            runs[-1][1] = runs[-1][1].rstrip() + ' ' + mark + ' '
        elif nxt[0][0] not in ('f', 'q'):
            nxt[0][1] = ' ' + mark + ' ' + nxt[0][1].lstrip()
        else:
            runs.append(['', ' ' + mark + ' '])
        for r in nxt:
            if runs[-1][0] == r[0] and r[0] != 'f': runs[-1][1] += r[1]
            else: runs.append(r)
        prev.setdefault('idtext', plain(prev['runs']))
        prev['runs'] = runs; prev['pids'] = prev['pids'] + [p['pid']]; prev['last'] = p['last']
        remap[k] = len(out) - 1
    remap[len(flat)] = len(out)
    return out, remap

# --- TOC labels that Shamela cut short ------------------------------------------------------------------------------
def full_title(title, text):
    """«[فصل] … قال الله تعالى كذ» -> «… كذا»: when the TOC label is a cut-off prefix of the heading's opening line,
    finish its last word from the text, and run on past a dangling particle («… بالقراءة في» -> «… في الصبح»)"""
    tw, xw = title.split(), text.split()
    if len(tw) < 4 or len(xw) <= len(tw): return title
    for t, x in zip(tw[:-1], xw):
        if norm(t) != norm(x): return title
    k = len(tw) - 1
    last, word = norm(tw[k]), norm(xw[k])
    if not last or not word.startswith(last): return title
    if last == word and last not in FUNC: return title
    out = tw[:k] + [xw[k]]
    while norm(out[-1]) in FUNC and len(out) < len(xw) and len(out) < len(tw) + 4:
        out.append(xw[len(out)])
    return ' '.join(out)

summary = []
allbooks = []
for B in BOOKS:
    pages = []
    for f in sorted(glob.glob(f'{SH}/raw/{B["id"]}/*.html')):
        pg = parse_page(f)
        if pg: pages.append(pg)
    pages.sort(key=lambda p: p['pid'])
    for pg in pages: pg['pnum'] = B.get('pnums', {}).get(pg['pid'], pg['pnum'])
    # a hamesh that opens with unnumbered lines continues the previous page's last note («... =» / «= ...»)
    # a note may run over several pages, so the pointer to the last real note survives pages whose hamesh is only
    # a continuation; a page with no hamesh at all ends the chain
    last, prev_pid = None, None   # last = (page, note number)
    for pg in pages:
        if pg['cont']:
            more = '\n'.join(pg['cont'])
            if last is not None and prev_pid == pg['pid'] - 1:
                lp, n = last
                lp['notes'][n] = re.sub(r'\s*=\s*$', '', lp['notes'][n]) + '\n' + re.sub(r'^=\s*', '', more)
            else:   # an unnumbered note of its own (الآجري p.170: the editor's closing words)
                pg['notes'][0] = more
        if pg['notes'] and set(pg['notes']) != {0}: last = (pg, max(pg['notes']))
        elif not pg['cont']: last = None
        prev_pid = pg['pid']
    # merge TOC: keyed by (pid,title)
    seen = {}
    order = 0
    for pg in pages:
        stack = []
        for depth, pid, title in pg['toc']:
            stack = stack[:depth] + [title]
            k = (pid, title, depth)
            if k not in seen:
                seen[k] = dict(pid=pid, title=title, depth=depth, path=list(stack), o=order); order += 1
    toc = sorted(seen.values(), key=lambda x: (x['pid'], x['depth'], x['o']))
    if B.get('flat_toc'): toc = [n for n in toc if n['depth'] == 0]
    if B.get('topics'):   # only some pages were fetched: headings on the others have nowhere to go
        have = {pg['pid'] for pg in pages}
        toc = [n for n in toc if n['pid'] in have]
    # flatten paragraphs with (pid, pnum, footnote-key)
    flat = []
    drop = set(B.get('drop_pids', []))
    for pg in pages:
        if pg['pid'] in drop: continue
        paras = pg['paras']
        if pg['pid'] in B.get('marks', {}):
            a, b = B['marks'][pg['pid']]
            assert sum(t.count(a) for p in paras for c, t in p) == 1
            for p in paras:
                for r in p: r[1] = r[1].replace(a, b)
        for k in sorted((i for pid, i in B.get('glue', []) if pid == pg['pid']), reverse=True):
            prev, cur = paras[k - 1], paras.pop(k)
            if prev[-1][0] == cur[0][0]: prev[-1][1] += ' ' + cur[0][1]; prev += cur[1:]
            elif prev[-1][0] == 'q': prev += [['', ' ' + cur[0][1]]] + cur[1:] if cur[0][0] == '' else [['', ' ']] + cur
            else: prev[-1][1] += ' '; prev += cur
        if B.get('topics'):
            paras = [quran_runs(p, pg['notes']) for p in paras]
            # «الباب الثاني» | «في كراهة تسخط البنات»: a chapter heading printed on two lines is one heading
            k = 0
            while k + 1 < len(paras):
                t0, t1 = plain(paras[k]).strip(), plain(paras[k + 1]).strip()
                if re.fullmatch(r'الباب\s+\S+(\s+\S+)?(\s+\S+)?', t0) and len(paras[k]) == 1 and t1.startswith('في ') and len(t1.split()) <= 14:
                    paras[k:k + 2] = [[[paras[k][0][0], t0 + ' ' + plain(paras[k + 1]).strip()]]]
                k += 1
        paras = mark_notes(paras, pg['notes'])
        for i, p in enumerate(paras):
            # footnote runs carry their page, so that a paragraph can run over two pages
            runs = [['f', (pg['pid'], t)] if c == 'f' else [c, t] for c, t in p]
            flat.append(dict(pid=pg['pid'], pnum=pg['pnum'], i=i, runs=runs, pids=[pg['pid']], last=i == len(paras) - 1))
    notes = {pg['pid']: pg['notes'] for pg in pages}
    pnum = {pg['pid']: pg['pnum'] for pg in pages}
    # place each TOC node at a paragraph index
    def locate(node):
        cands = [k for k, x in enumerate(flat) if x['pid'] == node['pid']]
        if not cands:
            later = [k for k, x in enumerate(flat) if x['pid'] > node['pid']]
            return later[0] if later else len(flat)
        if 'i' in node: return cands[node['i']]
        if node['pid'] in B.get('place', {}): return cands[B['place'][node['pid']]]
        nt = norm(node['title'])[:40]
        for k in cands:
            if norm(plain(flat[k]['runs']))[:len(nt) + 6].find(nt[:25]) >= 0:
                return k
        # «[فصل] قال العلماء رضي الله عنهم ولا يمتنع ...»: the TOC title is taken from further into the opening line
        core = re.sub(r'^فصل\s*', '', nt)[:25]
        for k in cands:
            t = norm(plain(flat[k]['runs']))
            if t.startswith('فصل') and core in t[:200]:
                return k
        WARN.append('%s: heading not found on p%d, placed at page top: %s' % (B['key'], node['pid'], node['title'][:50]))
        return cands[0]
    retitle = {}
    def subhead(k):
        """the editor's short marginal heading printed as its own line just above a [فصل] («إخلاص المعلم له»)"""
        if k <= 0 or k >= len(flat) or flat[k - 1]['pid'] != flat[k]['pid']: return False
        t = plain(flat[k - 1]['runs']).strip()
        return (len(flat[k - 1]['runs']) == 1 and len(t.split()) <= 5 and not re.match(r'^[\[٠-٩*]', t)
                and not re.search(r'[.:،,]$', t) and norm(t) != 'والله اعلم' and plain(flat[k]['runs']).lstrip().startswith('[فصل]'))
    for n in toc:
        n['at'] = locate(n)
        if n['at'] < len(flat):
            full = full_title(n['title'], plain(flat[n['at']]['runs']))
            if full != n['title']:
                retitle[n['title']] = full
                WARN.append('%s p%d: TOC title completed from the text: …%s → …%s' % (B['key'], n['pid'], n['title'][-20:], full[-30:]))
        if B.get('subheads') and subhead(n['at']):
            n['at'] -= 1
            flat[n['at']]['runs'] = [['r', flat[n['at']]['runs'][0][1]]]; flat[n['at']]['sub'] = True
    for x in B.get('extra', []):
        n = dict(x, o=-1)
        n['at'] = locate(n)
        parent = [t for t in toc if t['at'] <= n['at'] and t['depth'] < n['depth'] and not t.get('skip')]
        parent = max(parent, key=lambda t: (t['at'], t['depth']))['path'][:n['depth']] if parent else []
        n['path'] = parent + [n['title']]
        toc.append(n)
    # a paragraph that a printed page break cut mid-sentence is joined to its continuation, with an inline page mark
    # (in a book fetched by ranges, pages either side of a gap are not neighbours)
    flat, remap = join_page_breaks(B, flat, {n['at'] for n in toc},
                                   {pg['pid']: pg['pid'] for pg in pages} if B.get('topics') else {pg['pid']: k for k, pg in enumerate(pages)})
    for n in toc: n['at'] = remap[n['at']]
    def chapter(n):   # the chosen chapter a heading belongs to: the top of its path, or (`nested`) the one found on it
        if B.get('nested'): return next((x for x in n['path'] if x in B['topics']), None)
        return n['path'][0]
    # skip subtrees
    def skipped(n):
        if B.get('topics') and (chapter(n) not in B['topics'] or (n['o'] >= 0 and n['title'] in B.get('skip_nodes', []))):
            return True
        return n.get('skip') or any(s in n['path'] for s in B['skip'])
    # boundaries; the text before the first TOC node (a book card) is not part of any chapter
    bounds = sorted({n['at'] for n in toc} | {len(flat)})
    nodes_at = {}
    for n in toc: nodes_at.setdefault(n['at'], []).append(n)
    readings = []
    for a, b in zip(bounds, bounds[1:]):
        if b <= a: continue
        node = max(nodes_at[a], key=lambda n: (n['depth'], n.get('skip', False)))
        if skipped(node): continue
        readings.append(dict(node=node, paras=flat[a:b]))
    if bounds and bounds[0] > 0:
        WARN.append('%s: %d paragraphs before the first heading dropped (p%d)' % (B['key'], bounds[0], flat[0]['pid']))
    # small spans join their neighbours inside the same top-level chapter; a reading is titled by the heading it opens with
    def top(r):
        return chapter(r['node']) if B.get('nested') else top_label(r)
    def top_label(r):   # the chapter a reading belongs to (Ibn Kathir's chapters sit one level under «كتاب فضائل القرآن»)
        pth = [x for x in r['node']['path'] if x not in B.get('wrappers', [])]
        return pth[0] if pth else r['node']['path'][0]
    def wc(r): return sum(words(p['runs']) for p in r['paras'])
    # a small span (a short فصل) joins the reading before it in the same chapter, which keeps its title;
    # a small chapter opening instead takes in what follows. Chapters themselves are never merged.
    merged = []
    for r in readings:
        r = dict(r, subs=[])
        q = merged[-1] if merged else None
        if q and top(q) == top(r) and ((wc(r) < 150 and wc(q) + wc(r) <= 500) or (wc(q) < 150 and wc(q) + wc(r) <= 1500)):
            q['paras'] = q['paras'] + r['paras']; q['subs'].append(r['node']['title'])
            continue
        merged.append(r)
    # a small last section of a chapter goes back into the reading before it
    for k in range(len(merged) - 1, 0, -1):
        r, q = merged[k], merged[k - 1]
        if wc(r) < 150 and top(q) == top(r) and wc(q) + wc(r) <= 800 and (k + 1 == len(merged) or top(merged[k + 1]) != top(r)):
            q['paras'] = q['paras'] + r['paras']; q['subs'] += [r['node']['title']] + r['subs']; del merged[k]
    # split long readings, preferring cuts at the start of a unit, never mid-sentence across a page break
    out = []
    for r in merged:
        ps = r['paras']; total = sum(words(p['runs']) for p in ps)
        if total <= 1500:
            out.append(dict(r, part=None)); continue
        nparts = max(2, round(total / 1100))
        size = total / nparts
        cum = [0]
        for p in ps: cum.append(cum[-1] + words(p['runs']))
        cuts = []
        for k in range(1, nparts):
            goal = k * size
            best = None
            for reach in (0.4, 0.75):
                for j in range(1, len(ps)):
                    if cuts and j <= cuts[-1]: continue
                    s = cut_score(ps[j - 1], ps[j])
                    if not s: continue
                    dist = abs(cum[j] - goal) / size
                    if dist > reach: continue
                    if cum[j] - (cum[cuts[-1]] if cuts else 0) < 300 or total - cum[j] < 300: continue
                    key = (dist - 0.15 * s)
                    if best is None or key < best[0]: best = (key, j)
                if best: break
            if best: cuts.append(best[1])
            else: WARN.append('%s: no clean cut in %s near %d words' % (B['key'], r['node']['title'][:40], goal))
        parts = [ps[a:b] for a, b in zip([0] + cuts, cuts + [len(ps)])]
        for k, pp in enumerate(parts):
            out.append(dict(node=r['node'], paras=pp, part=(k + 1, len(parts)) if len(parts) > 1 else None))
    # emit
    refs, lastpara = set(), {}
    for r in out:
        for p in r['paras']:
            for pid in p['pids']: lastpara[pid] = p
            refs.update(t for c, t in p['runs'] if c == 'f')
    if B.get('topics'):
        for p in flat: refs.update(t for c, t in p['runs'] if c == 'f')
    items = []
    for k, r in enumerate(out):
        ps = r['paras']
        used = {}
        body = []
        for p in ps:
            runs = []
            for c, t in p['runs']:
                if c == 'f':
                    key = t
                    if key not in used: used[key] = len(used) + 1
                    runs.append(['f', used[key]])
                else:
                    runs.append([c, t])
            body.append(dict(pg=p['pnum'], r=runs))
        fns = [dict(n=v, pg=pnum[pid], t=notes[pid][num]) for (pid, num), v in sorted(used.items(), key=lambda x: x[1])]
        # notes with no marker in the text (a misnumbered marker in the source, or an unnumbered note) are still shown,
        # under the reading that holds the end of their page
        for p in ps:
            for pid in p['pids']:
                if lastpara.get(pid) is p:
                    for num in sorted(notes[pid]):
                        if (pid, num) not in refs:
                            fns.append(dict(n=len(fns) + 1, pg=pnum[pid], t=notes[pid][num], x=1))
                            WARN.append('%s p%d: note %d has no marker in the text; listed unanchored' % (B['key'], pid, num))
        path = [retitle.get(x, x) for x in r['node']['path'] if x not in (B['title'],)]
        if B.get('nested'): path = path[path.index(chapter(r['node'])):]
        title = retitle.get(r['node']['title'], r['node']['title'])
        if B.get('titles'):   # a bare «الحديث التاسع عشر» says nothing in a topic list: add the hadith's opening words
            path = [B['titles'].get(x, x) for x in path]; title = B['titles'].get(title, title)
        first = ps[1] if ps[0].get('sub') and len(ps) > 1 else ps[0]   # ids predate the moved marginal headings
        # ids also predate the completed titles and the page-break joins: they hash the TOC label and the unjoined text
        rid = B['key'] + '-' + hashlib.sha1((r['node']['title'] + '|' + first.get('idtext', plain(first['runs']))[:200]).encode()).hexdigest()[:8]
        while any(it['id'] == rid for it in items): rid += 'b'
        w = sum(words(p['runs']) for p in ps)
        vs = []
        for p in ps:
            rr = [x for x in p['runs'] if x[0] != 'f' and x[1].strip()]
            for j in range(len(rr) - 1):
                if rr[j][0] == 'q' and rr[j + 1][0] == 'r' and re.match(r'^\s*\[[^\]]+:\s*[٠-٩]+', rr[j + 1][1]):
                    qt = re.sub(r'\s*⦗[٠-٩]+⦘\s*', ' ', rr[j][1]).strip().strip('{}').strip()
                    if 20 <= len(qt) <= 160 and re.search(KW, norm(qt)):
                        vs.append([qt, rr[j + 1][1].strip()])
        items.append(dict(id=rid, v=vs[:3] or None, t=title, path=path, part=r['part'], sp=[ps[0]['pid'], ps[-1]['pids'][-1]],
                          pp=[ps[0]['pnum'], pnum[ps[-1]['pids'][-1]]], w=w, body=body, fn=fns))
        if B.get('topics'): 
            ch = chapter(r['node'])
            items[-1]['topic'] = B['topics'][ch]
            if B.get('parts'): items[-1]['parts'] = B['parts'] if isinstance(B['parts'], str) else B['parts'][ch]
    ids = [x['id'] for x in items]
    assert len(ids) == len(set(ids)), 'dup ids ' + B['key']
    meta = {k: B[k] for k in ('key', 'id', 'title', 'author', 'died', 'edition', 'note')}
    meta['readings'] = [{k: x[k] for k in ('id', 't', 'path', 'part', 'pp', 'sp', 'w', 'v', 'topic', 'parts') if x.get(k) is not None or k in ('part',)} for x in items]
    allbooks.append(meta)
    json.dump(items, open(f'{OUT}/{B["key"]}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    summary.append((B['key'], len(pages), len(items), sum(x['w'] for x in items), sum(len(x['fn']) for x in items)))
json.dump(allbooks, open(f'{OUT}/' + ('new_books.json' if ONLY else 'books.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
for s in summary: print('book %s: %d pages, %d readings, %d words, %d footnotes' % s)
for w in WARN: print('warn:', w)
if os.environ.get('JOINS'):
    for j in JOINS: print('join %s p%d|p%d [%s] …%s ⦗|⦘ %s…' % j)
print('page-break joins:', {k: sum(1 for j in JOINS if j[0] == k) for k in ('ajurri', 'tibyan', 'ibnkathir')})
