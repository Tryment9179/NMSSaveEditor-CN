"""从 ui_plan.json 里滤出「真正的界面文本」，排除框架键/样式串/资源名。"""
import json, re, os, sys, collections

WORK = os.path.dirname(os.path.abspath(__file__))
plan = json.load(open(os.path.join(WORK, 'ui_plan.json'), encoding='utf-8'))

# 明显不是给人看的文本
NOISE = [
    re.compile(r'^[\d,\s]*(?:fill|default|center|left|right|top|bottom|grow|'
               r'min|max|px|dlu|seg|push)[\d,\s\w]*$', re.I),   # FlatLaf 样式串
    re.compile(r'^[\d,\s\.]+$'),                              # 纯数字/标点
    re.compile(r'^[\s:.,#/\\\-_=+|]*$'),                      # 纯分隔符
    re.compile(r'^(?:MainFrame|Tree|Inventory|Frigate|Settlement|FlatLaf|'
               r'Table|List|Component|Button|Label|Panel|Scroll)\.'),  # 资源/属性键
    re.compile(r'^(?:java|os|user|file|line|sun)\.[\w\.]+$'),  # 系统属性名
    re.compile(r'^(?:LookAndFeel|InventoryScaling|South|Center|North|East|West|'
               r'Main|Manager|root|Center)$'),                # 框架常量值
    re.compile(r'^M{6,}$'),                                   # 掩码串
    re.compile(r'^UI-[\w\-]+\.(?:PNG|JPG|GIF)$', re.I),       # 图标文件名
    re.compile(r'^[a-z]{1,3}$'),                              # 太短的小写词
    re.compile(r'^[\x00-\x1f]+$'),
]

rows = []
for k, v in plan.items():
    cls, s = k.split('\t', 1)
    if re.search(r'[　-鿿]', s):
        continue                      # 已汉化
    if any(p.search(s) for p in NOISE):
        continue
    if len(s.strip()) < 2:
        continue
    rows.append((cls, s, v['refs'], v['sites']))

print(f'疑似待汉化的界面文本: {len(rows)} 条\n')
bycls = collections.defaultdict(list)
for cls, s, refs, sites in rows:
    bycls[cls].append((s, refs))

for cls in sorted(bycls):
    print(f'--- {cls}')
    for s, refs in sorted(set(bycls[cls])):
        flag = '' if refs == 1 else f'  ⚠refs={refs}'
        print(f'    {s!r}{flag}')
