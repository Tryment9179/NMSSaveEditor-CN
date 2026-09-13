"""为每个未汉化的界面字符串给出「所在类 + 该类内引用次数」。

引用次数==1 且是界面站点 → 按类替换即可（安全）。
引用次数>1 → 该字符串在本类内还有别的用途，需谨慎，暂不动。
"""
import zipfile, sys, os, re, collections, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass, uisite

JAR = uisite.JAR
BATCH = 120
WORK = os.path.dirname(os.path.abspath(__file__))

with zipfile.ZipFile(JAR) as z:
    entries = [(n, z.read(n)) for n in z.namelist()
               if n.startswith('nomanssave/') and n.endswith('.class')]

plan = collections.defaultdict(lambda: {'sites': 0, 'refs': 0})
for i in range(0, len(entries), BATCH):
    batch = entries[i:i + BATCH]
    texts = uisite.split_javap(
        uisite.run_javap([n[:-6].replace('/', '.') for n, _ in batch]))
    for name, data in batch:
        t = texts.get(name[:-6])
        if t is None:
            continue
        refs = collections.Counter(re.findall(r'// String (.*)$', t, re.M))
        sites = uisite.sites_from_text(t, data) or []
        for s in sites:
            if uisite.has_cjk(s['text']):
                continue
            e = plan[(name, s['text'])]
            e['sites'] += 1
            e['refs'] = refs.get(s['text'], 1)
    print(f'  {i + len(batch)}/{len(entries)}', file=sys.stderr)

rows = sorted(plan.items(), key=lambda kv: (kv[1]['refs'] > 1, kv[0][0]))
json.dump({f'{c}\t{s}': v for (c, s), v in rows},
          open(os.path.join(WORK, 'ui_plan.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

safe = [r for r in rows if r[1]['refs'] == 1]
risky = [r for r in rows if r[1]['refs'] > 1]
print(f'\n=== 可安全按类替换 ({len(safe)} 条) ===')
for (c, s), v in safe:
    print(f'  {c:28s} {s!r}')
print(f'\n=== 本类内有多处引用，需谨慎 ({len(risky)} 条) ===')
for (c, s), v in risky:
    print(f'  {c:28s} {s!r}  refs={v["refs"]}')
