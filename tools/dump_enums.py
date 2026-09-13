"""导出所有枚举类的常量（按声明顺序）与当前 toString 实现。"""
import zipfile, struct, sys, os, re, json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass, cmod, uisite

JAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
WORK = os.path.dirname(os.path.abspath(__file__))

with zipfile.ZipFile(JAR) as z:
    names = [n for n in z.namelist()
             if n.startswith('nomanssave/') and n.endswith('.class')]
    enums = []
    for nm in names:
        data = z.read(nm)
        p = jclass.parse(data)
        o = p['cp_end']
        sup = struct.unpack_from('>HHH', data, o)[2]
        try:
            if p['cp'][struct.unpack('>H', p['cp'][sup][1])[0]][1].decode() != 'java/lang/Enum':
                continue
        except Exception:
            continue
        enums.append(nm[:-6])
    blobs = {n: z.read(n + '.class') for n in enums}

text = uisite.run_javap([n.replace('/', '.') for n in enums])
by = uisite.split_javap(text)

out = {}
for n in enums:
    t = by.get(n, '')
    m = re.search(r'static \{\};.*?(?=\n  \S.*;$|\Z)', t, re.S)
    consts = re.findall(r'// String (.*)$', m.group(0), re.M) if m else []
    ts = re.search(r'public java\.lang\.String toString\(\);\s*\n\s*Code:\s*\n(.*?)(?=\n\n|\Z)',
                   t, re.S)
    out[n] = {'consts': consts,
              'has_tostring': ('toString', '()Ljava/lang/String;') in cmod.list_methods(blobs[n]),
              'tostring_body': ts.group(1).strip() if ts else None}

json.dump(out, open(os.path.join(WORK, 'enums.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

for n, v in sorted(out.items(), key=lambda kv: -len(kv[1]['consts'])):
    print(f"=== {n}  ({len(v['consts'])} 项, toString={'有' if v['has_tostring'] else '无'})")
    print('    ' + '  '.join(v['consts']))
