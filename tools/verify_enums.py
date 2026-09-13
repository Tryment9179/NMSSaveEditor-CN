"""严格校验：枚举里被改成中文的字符串，必须【不是】常量名（全大写标识符）。

枚举常量名是存档标识符，一旦被翻成中文就会读不出/写不对存档。
"""
import zipfile, struct, sys, os, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass, uisite

ORIG = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor.jar'
CN = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
CJK = re.compile(r'[\u3000-\u9fff]')
CONSTNAME = re.compile(r'^[A-Z][A-Z0-9_]*$')      # 常量名特征：全大写+下划线


def enum_names(jar):
    out = {}
    with zipfile.ZipFile(jar) as z:
        names = [n for n in z.namelist()
                 if n.startswith('nomanssave/') and n.endswith('.class')]
        enums = []
        for nm in names:
            d = z.read(nm)
            p = jclass.parse(d)
            sup = struct.unpack_from('>HHH', d, p['cp_end'])[2]
            try:
                if p['cp'][struct.unpack('>H', p['cp'][sup][1])[0]][1].decode() != 'java/lang/Enum':
                    continue
            except Exception:
                continue
            enums.append(nm[:-6])
    by = uisite.split_javap(uisite.run_javap([n.replace('/', '.') for n in enums], jar=jar))
    for n in enums:
        t = by.get(n, '')
        m = re.search(r'static \{\};.*?(?=\n  \S.*;$|\Z)', t, re.S)
        out[n] = re.findall(r'// String (.*)$', m.group(0), re.M) if m else []
    return out


a, b = enum_names(ORIG), enum_names(CN)
bad, ok = [], 0

for n in sorted(set(a) | set(b)):
    ta, tb = a.get(n, []), b.get(n, [])
    if ta == tb:
        continue
    for x, y in zip(ta, tb):
        if x == y or not CJK.search(y):
            continue
        if CONSTNAME.match(x):
            bad.append((n, x, y))
        else:
            ok += 1

print(f'被改成中文的字符串: {ok + len(bad)} 处')
print(f'  其中落在「显示名字段」: {ok} 处  ✓')
print(f'  其中落在「常量名」:    {len(bad)} 处')
if bad:
    print('\n❌ 常量名被改动（会破坏存档）：')
    for n, x, y in bad:
        print(f'   {n}: {x!r} -> {y!r}')
    sys.exit(1)
print('\n✓ 通过：没有任何枚举常量名被翻译')
