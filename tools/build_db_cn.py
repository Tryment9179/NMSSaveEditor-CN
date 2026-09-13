"""用官方中文回填游戏数据库 XML，并重新打包进 jar。

处理的文件：items.xml / rewards.xml / frigates.xml / settlements.xml / words.xml
用法: python build_db_cn.py [输出jar路径]
"""
import json, re, os, sys, collections, zipfile, shutil
import xml.etree.ElementTree as ET
import patch_jar

WORK = os.path.dirname(os.path.abspath(__file__))
SRC = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor.jar'
DB = 'nomanssave/db/'


def build_index():
    en2cn = json.load(open(os.path.join(WORK, 'official_en.json'), encoding='utf-8'))
    cn = json.load(open(os.path.join(WORK, 'official_cn.json'), encoding='utf-8'))
    bucket = collections.defaultdict(set)
    for k, e in en2cn.items():
        c = cn.get(k)
        if e and c:
            bucket[e.strip()].add(c)
    return {e: next(iter(s)) for e, s in bucket.items() if len(s) == 1}


BASEFILE = [SRC]   # 可被 main 改写为「已做界面汉化的 jar」

def load(name):
    with zipfile.ZipFile(BASEFILE[0]) as z:
        return z.read(DB + name)


EXTRA = {}   # 由 main 填充：人工翻译表作为官方映射的补充


def tr(s, safe):
    if not s:
        return None
    key = s.strip()
    return safe.get(key) or EXTRA.get(key)


def load_extra_translations():
    """人工翻译表（translations.json）—— 用于官方映射表因「一词多译」而跳过的条目，
    例如 settlements 里的 'Haunted'（官方有译名但歧义，需按语境人工指定）。"""
    p = os.path.join(WORK, 'translations.json')
    if not os.path.exists(p):
        return {}
    return json.load(open(p, encoding='utf-8'))


FILL = {}       # 补译表：{words: {...}, rewards: {...}, frigates: {...}, items: {...}}
ITEMFILL = {}   # items.xml 的物品名补译（官方库有候选但因一词多译被跳过）


def load_fills():
    """words.xml / rewards.xml 的补译表。

    这两个文件的条目在官方库里都是「一英文多中文」（如 fear -> 害怕/恐惧），
    被保守的唯一匹配策略跳过了。补译表给出确定选择，避免污染其它文件。
    """
    out = {}
    for f in ('words_fill.json', 'rewards_fill.json', 'frigates_fill.json',
              'items_fill.json'):
        p = os.path.join(WORK, f)
        if os.path.exists(p):
            out.update(json.load(open(p, encoding='utf-8')))
    return out


def process_by_id(name, attr, id_attr, safe, fill):
    """按 id 查补译表（rewards.xml 的奖励名与官方 key 一一对应）。"""
    root = ET.fromstring(load(name))
    hit = tot = 0
    for el in root:
        v = el.get(attr)
        if not v:
            continue
        tot += 1
        cn = tr(v, safe) or fill.get(el.get(id_attr))
        if cn:
            el.set(attr, cn)
            hit += 1
    return ET.tostring(root, encoding='unicode'), hit, tot


def process_filled(name, attr, safe, fill):
    """先查官方唯一映射，再查补译表。"""
    root = ET.fromstring(load(name))
    hit = tot = 0
    for el in root:
        v = el.get(attr)
        if not v:
            continue
        tot += 1
        cn = tr(v, safe) or fill.get(v.strip())
        if cn:
            el.set(attr, cn)
            hit += 1
    return ET.tostring(root, encoding='unicode'), hit, tot


def load_desc_sources():
    """描述的三条来源：官方直查 / 我方翻译 / 由物品名推导官方描述 key"""
    manual = json.load(open(os.path.join(WORK, 'desc_manual.json'), encoding='utf-8'))
    en2cn = json.load(open(os.path.join(WORK, 'official_en.json'), encoding='utf-8'))
    cn = json.load(open(os.path.join(WORK, 'official_cn.json'), encoding='utf-8'))
    name_keys = collections.defaultdict(list)
    for k, e in en2cn.items():
        if e and re.search(r'_NAME(_L|_U)?$', k):
            name_keys[e.strip()].append(k)

    def via_name(en_name):
        for k in name_keys.get((en_name or '').strip(), []):
            base = re.sub(r'_NAME(_L|_U)?$', '', k)
            v = cn.get(base + '_DESCRIPTION') or cn.get(base + '_DESC')
            if v:
                return v
        return None
    return manual, via_name


def process_items(safe):
    root = ET.fromstring(load('items.xml'))
    manual, via_name = load_desc_sources()
    stat = collections.Counter()
    for el in root:
        # ⚠ 必须先记下英文原名：下面会把 name 改写成中文，
        #   而描述推导依赖英文名去查官方 key，顺序错了就全部落空。
        en_name = el.get('name')
        for attr in ('name', 'subtitle'):
            en = el.get(attr)
            if not en:
                continue
            stat[f'{attr}_t'] += 1
            cn = tr(en, safe) or ITEMFILL.get(en.strip())
            if cn:
                el.set(attr, cn)
                stat[f'{attr}_hit'] += 1
        d = el.find('description')
        if d is not None and (d.text or '').strip():
            stat['desc_t'] += 1
            txt = d.text.strip()
            cn = safe.get(txt) or manual.get(txt) or via_name(en_name)
            if cn:
                d.text = cn
                stat['desc_hit'] += 1
    return ET.tostring(root, encoding='unicode'), stat


def process_flat(name, attrs, safe):
    """处理 rewards/frigates/settlements 这类简单结构。"""
    root = ET.fromstring(load(name))
    hit = tot = 0
    for el in root:
        for a in attrs:
            v = el.get(a)
            if not v:
                continue
            tot += 1
            cn = tr(v, safe)
            if cn:
                el.set(a, cn)
                hit += 1
    return ET.tostring(root, encoding='unicode'), hit, tot


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else r'E:\a修改器\_work\db_test.jar'
    safe = build_index()
    global EXTRA
    EXTRA = load_extra_translations()
    FILL.update(load_fills())
    ITEMFILL.update(FILL.get('items', {}))
    print(f'补译表: words={len(FILL.get("words", {}))} '
          f'rewards={len(FILL.get("rewards", {}))}')
    # 第二个参数：以"已完成界面汉化的 jar"为基底，避免丢失界面汉化
    if len(sys.argv) > 2:
        BASEFILE[0] = sys.argv[2]
    print(f'无歧义官方映射: {len(safe):,}')
    print(f'基底 jar: {BASEFILE[0]}\n')

    changed = {}

    xml, st = process_items(safe)
    changed[DB + 'items.xml'] = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
                                 + xml).encode('utf-8')
    print('items.xml:')
    for f in ('name', 'subtitle', 'desc'):
        print(f'   {f:9s} {st[f+"_hit"]:5,}/{st[f+"_t"]:5,}')

    xml, hit, tot = process_filled('frigates.xml', 'name', safe,
                                   FILL.get('frigates', {}))
    changed[DB + 'frigates.xml'] = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
                                    + xml).encode('utf-8')
    print(f'frigates.xml: {hit}/{tot}')

    for fn, attrs in (('settlements.xml', ['name', 'description']),):
        xml, hit, tot = process_flat(fn, attrs, safe)
        changed[DB + fn] = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
                            + xml).encode('utf-8')
        print(f'{fn}: {hit}/{tot}')

    xml, hit, tot = process_by_id('rewards.xml', 'name', 'id', safe,
                                  FILL.get('rewards', {}))
    changed[DB + 'rewards.xml'] = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
                                   + xml).encode('utf-8')
    print(f'rewards.xml: {hit}/{tot}')

    xml, hit, tot = process_filled('words.xml', 'text', safe,
                                   FILL.get('words', {}))
    changed[DB + 'words.xml'] = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
                                 + xml).encode('utf-8')
    print(f'words.xml: {hit}/{tot}')

    if os.path.abspath(out) != os.path.abspath(BASEFILE[0]):
        shutil.copy2(BASEFILE[0], out)
    # 用内存方式替换 zip 内的文本条目
    tmp = out + '.tmp'
    with zipfile.ZipFile(out) as zin, \
         zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = changed.get(item.filename)
            if data is None:
                data = zin.read(item.filename)
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.compress_type = item.compress_type
            zi.external_attr = item.external_attr
            zout.writestr(zi, data)
    os.replace(tmp, out)
    print(f'\n已生成 {out}  ({os.path.getsize(out):,} 字节)')


if __name__ == '__main__':
    main()
