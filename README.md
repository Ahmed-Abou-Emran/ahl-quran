# أهل القرآن

تطبيق شخصي للقرآن: كتب الأئمة في تعظيم القرآن وآداب أهله، وورد التلاوة اليومي، والحفظ مع المراجعة المتباعدة.

https://ahmed-abou-emran.github.io/ahl-quran/

## الكتب

النصوص منقولة كما هي من [المكتبة الشاملة](https://shamela.ws)، بأرقام صفحات الطبعات المطبوعة وحواشي محققيها، مقسّمة على أبواب مؤلفيها. لم يُضف إليها كلام من غيرها.

- **التبيان في آداب حملة القرآن**، للنووي (ت ٦٧٦هـ). تحقيق محمد الحجار.
- **أخلاق أهل القرآن**، للآجري (ت ٣٦٠هـ). تحقيق محمد عمرو عبد اللطيف. يروي بأسانيده، وفيها الصحيح والضعيف؛ وما حكم عليه المحقق ظاهر في الحواشي.
- **فضائل القرآن**، لابن كثير (ت ٧٧٤هـ). تحقيق أبي إسحاق الحويني.

أُسقط ما ليس من كلام المؤلفين: مقدمات المحققين وفهارسهم، و«الفوائد المزيدة» الملحقة بالتبيان، وباب ضبط الأسماء.

## ما فيه

- **اليوم**: آية مما استشهد به الأئمة، وورد اليوم، وحفظ اليوم، والقراءة التالية.
- **القراءة**: الأسانيد مختصرة إلى آخر راوٍ (تُظهرها بلمسة)، والآيات بين ﴿﴾، والحواشي عند رقمها، و«تمّت» و«مهم» و«فائدتك»، والبحث بلا تشكيل.
- **الورد**: مدة الختمة، ثم صفحات اليوم في مصحف المدينة من حيث وقفت. لا دَين على يوم فات.
- **الحفظ**: الاتجاه والمقدار اليومي، ومراجعة على ١، ٣، ٧، ١٤، ٣٠، ٦٠، ١٢٠ يومًا (متقن / فيه تردد / نسيته)، وإضافة ما تحفظه من قبل.
- **الحساب**: الدخول بالبريد ورمز من ستة أرقام (الحساب نفسه الذي في القطوف)، فيُحفظ التقدّم ويظهر على كل جهاز.
- **التثبيت**: يُثبَّت على الشاشة الرئيسية ويعمل دون اتصال بعد أول فتح.

نص المصحف: [مشروع تنزيل](https://tanzil.net) بالرسم العثماني.

---

## Maintenance (English)

- `src/page.html` is the app page (also published as a private Claude artifact). `src/pwa_build.py <site dir> <repo dir>` wraps it into `index.html`, copies `data/`, writes `manifest.webmanifest`, icons and `sw.js` (content-hashed data cache).
- `src/parse.py <shamela dir> <out>` turns saved Shamela reader pages (`raw/<bookId>/NNNN.html`) into `data/books.json` + `data/<book>.json`.
- `src/check.mjs <dir> [shots]`: headless Chrome at phone width over all routes; `RAW=1` serves a built repo as-is, `STEPSF=steps.json` runs scripted steps, `SBMOCK=<url>` points sync at a local mock.
- Sync: Supabase table `progress(user_id, doc, data)` shared with Qutoof; this app's docs are `aq-reading`, `aq-wird`, `aq-hifz`, `aq-prefs`, each with a `u` timestamp, merged when two devices both changed a doc.
