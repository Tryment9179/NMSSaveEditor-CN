"""从「英文 MXML + 中文 MBIN」配对，产出官方 key -> 简体中文 对照表。

原理：同一游戏版本下，两个文件是同一张 cTkLocalisationTable，
      条目顺序严格一致。英文 MXML 提供 key 顺序与英文原文，
      中文 MBIN 的 value 区提供中文文本（按 null 分隔，一段一条）。
"""
import re, json, os, sys

LANGDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nms_lang')


def entries_from_mxml(path):
    """返回 [(key, english), ...] 保持文件顺序。"""
    txt = open(path, encoding='utf-8').read()
    out = []
    # 每条记录： _id="KEY"  ...  <Property name="English" value="..." />
    pat = re.compile(
        r'_id="([^"]+)">\s*'
        r'<Property name="Id" value="[^"]*" />\s*'
        r'<Property name="English" value="([^"]*)"',
        re.S)
    for m in pat.finditer(txt):
        key = m.group(1)
        eng = (m.group(2)
               .replace('&lt;', '<').replace('&gt;', '>')
               .replace('&quot;', '"').replace('&amp;', '&'))
        out.append((key, eng))
    return out


def values_from_mbin(path, expected):
    """从 value 区提取中文文本列表。"""
    data = open(path, 'rb').read()
    m = re.search(rb'(?:[\xe4-\xe9][\x80-\xbf]{2})+', data)
    if not m:
        return []
    p = m.start()
    start = data.rfind(b'\x00', max(0, p - 64), p) + 1
    parts = data[start:].split(b'\x00')
    # 第一段可能带记录标记（\x01\xaa\xaa\xaa 之类），剥离前导非文本字节
    # 段数 = 条目数 + 1（末尾会多一个空段）。严格取前 expected 段一一对应，
    # 不做"可打印性"过滤——那会误删含特殊标记的合法文本，造成整体错位。
    cleaned = []
    for seg in parts[:expected]:
        # 跳过开头的记录标记（如 \x01\xaa\xaa\xaa）：找第一个能成功解码的位置
        s = None
        for i in range(min(len(seg), 16)):
            try:
                s = seg[i:].decode('utf-8')
                break
            except UnicodeDecodeError:
                continue
        cleaned.append(s if s is not None else '')
    # 若多出一段（末尾空段等），按期望长度对齐
    if len(cleaned) > expected:
        cleaned = cleaned[:expected]
    return cleaned


def build(loc_name):
    mxml = os.path.join(LANGDIR, f'NMS_{loc_name}_ENGLISH.MXML')
    mbin = os.path.join(LANGDIR, f'NMS_{loc_name}_SIMPLIFIEDCHINESE.MBIN')
    if not (os.path.exists(mxml) and os.path.exists(mbin)):
        return None
    ents = entries_from_mxml(mxml)
    vals = values_from_mbin(mbin, len(ents))
    print(f'{loc_name}: 英文条目 {len(ents):,}   中文文本 {len(vals):,}  '
          f'{"✓ 数量一致" if len(ents)==len(vals) else "⚠ 数量不符"}')
    return ents, vals


if __name__ == '__main__':
    r = build('LOC1')
    if r:
        ents, vals = r
        table = {k: v for (k, _), v in zip(ents, vals)}
        eng = {k: e for k, e in ents}
        print()
        print('=== 抽样对照 ===')
        for k in list(table)[:8]:
            print(f'  {k:30s} | {eng[k][:42]:44s} | {table[k][:30]}')
        print()
        print('=== 校验：中文为空的条目 ===')
        empty = [k for k, v in table.items() if not v]
        print(f'  空值 {len(empty):,} 条')
        # 关键抽样：验证几个我们关心的词条
        print()
        print('=== 关键词条验证 ===')
        for probe in ['UI_FUEL1_NAME', 'EXOSUIT', 'MULTITOOL']:
            hit = [k for k in table if probe in k.upper()][:3]
            for k in hit:
                print(f'  {k:34s} -> {table[k][:40]!r}   (en: {eng[k][:34]!r})')
