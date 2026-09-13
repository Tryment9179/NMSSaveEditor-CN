"""为 items.xml 的 name/subtitle 生成补译表。

只处理「官方库有候选、但一词多译导致唯一匹配失败」的条目，
并加过滤：候选必须是短文本且不含标记，避免把长描述错填成物品名。
"""
import json, re, os, zipfile, collections
import xml.etree.ElementTree as ET

WORK = os.path.dirname(os.path.abspath(__file__))
CNJAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
CJK = re.compile(r'[\u3000-\u9fff]')
MARKUP = re.compile(r'<[A-Z_]+>')
BAD = re.compile(r'^[\d\s\.\-–—:;,\'"()\[\]{}<>/\\|+=*&%$#@!?~`]+$')


def ok(c, en):
    """候选是否适合当物品名。"""
    if not c or c == en or MARKUP.search(c):
        return False
    if len(c) > 20 or '\n' in c or BAD.match(c):
        return False
    if CJK.search(c) is None:
        return False          # 中文候选才要
    return True


en = json.load(open(os.path.join(WORK, 'official_en.json'), encoding='utf-8'))
cn = json.load(open(os.path.join(WORK, 'official_cn.json'), encoding='utf-8'))
rev = collections.defaultdict(collections.Counter)
for k, e in en.items():
    c = cn.get(k)
    if e and c:
        rev[e.strip()][c.strip()] += 1

z = zipfile.ZipFile(CNJAR)
root = ET.fromstring(z.read('nomanssave/db/items.xml'))

# 自动选取里明显不妥的手工指定
ITEM_FIX = {'Radiant Shard': '辐射碎片', 'V': 'V'}

fill = {}
for el in root:
    for attr in ('name', 'subtitle'):
        v = el.get(attr)
        if not v or CJK.search(v):
            continue
        if v in ITEM_FIX:
            fill[v] = ITEM_FIX[v]
            continue
        cands = rev.get(v.strip())
        if not cands:
            continue
        for c, _n in cands.most_common():
            if ok(c, v):
                fill[v] = c
                break

json.dump({'items': fill}, open(os.path.join(WORK, 'items_fill.json'), 'w',
                                encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'items 补译表生成 {len(fill)} 条，示例：')
for k, v in list(fill.items())[:18]:
    print(f'   {k[:34]:36s} -> {v}')
