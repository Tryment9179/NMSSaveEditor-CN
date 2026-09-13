"""全量扫描：列出所有「证实为界面调用」但尚未汉化的字符串。"""
import zipfile, subprocess, sys, os, collections, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass, uisite

JAR = uisite.JAR
BATCH = 120

with zipfile.ZipFile(JAR) as z:
    entries = [(n, z.read(n)) for n in z.namelist()
               if n.startswith('nomanssave/') and n.endswith('.class')]

print(f'待扫描 class: {len(entries)}', file=sys.stderr)

by_class = collections.defaultdict(list)
skipped = []
n_ui_total = n_done = 0

for i in range(0, len(entries), BATCH):
    batch = entries[i:i + BATCH]
    texts = uisite.split_javap(
        uisite.run_javap([n[:-6].replace('/', '.') for n, _ in batch]))
    for name, data in batch:
        key = name[:-6]
        text = texts.get(key)
        if text is None:
            skipped.append(name)
            continue
        sites = uisite.sites_from_text(text, data)
        if sites is None:
            skipped.append(name)
            continue
        for s in sites:
            n_ui_total += 1
            if uisite.has_cjk(s['text']):
                n_done += 1
            else:
                by_class[name].append(s['text'])
    print(f'  {i + len(batch)}/{len(entries)}', file=sys.stderr)

todo = {k: sorted(set(v)) for k, v in by_class.items() if v}
json.dump(todo, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  'ui_todo.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

allw = collections.Counter()
for v in todo.values():
    allw.update(v)

print(f'\n界面站点总数: {n_ui_total}  已汉化: {n_done}  待处理: {n_ui_total - n_done}')
print(f'待处理去重后: {len(allw)} 个字符串，分布在 {len(todo)} 个 class')
if skipped:
    print(f'⚠ 结构对不上而跳过: {len(skipped)} 个 class')
print('\n--- 待处理条目（按出现次数） ---')
for w, c in allw.most_common():
    print(f'  {c:3d}  {w!r}')
