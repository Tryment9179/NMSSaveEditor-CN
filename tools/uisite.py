"""指令级界面文本定位器。

思路：用 javap 拿到每条指令的**字节偏移**和它引用的常量池索引，
然后判断「紧跟在 ldc 之后的那串指令」是不是界面调用。
只有被证实是界面调用的那条 ldc 才会被改指向（见 patch_ui.py），
数据用途引用的同一个字符串常量保持原样 —— 存档安全。
"""
import re, subprocess, struct, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass

JAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'

# 判定为「界面调用」的指令模式
UI_CALL = re.compile(
    r'javax/swing/J(?:Label|Button|CheckBox|RadioButton|Menu|MenuItem|MenuBar|'
    r'TabbedPane|OptionPane|Frame|Dialog|ToggleButton|CheckBoxMenuItem)\.|'
    r'javax/swing/border/|'
    r'\.setText:|\.setTitle:|\.setToolTipText:|\.addTab:|'
    r'\.showMessageDialog:|\.showConfirmDialog:|\.showInputDialog:|'
    # 本程序自己的"加标签/加表格列"惯例：单字母方法，首个参数是 String。
    # 实例：ba.a(String,JComponent)、bN.a(String,xxx)、Application.a(String,int...)、
    #       X.a(String,JComponent)（javap 对当前类会省略类名）。
    # 放宽成通用规则 —— 宁可多报（人工筛），也不要漏扫。
    r'(?:[\w/$]+\.)?[a-z]:\(Ljava/lang/String;|'
    # 表头/选项常常是 String[] 字面量：ldc 之后直接 aastore
    r'aastore'
)

# 明确的数据用途（即使出现在界面调用附近也不翻）
DATA_CALL = re.compile(
    r'nomanssave/eY\.|'
    r'java/lang/String\.equals|java/lang/String\.equalsIgnoreCase|'
    r'\.hashCode:|java/util/(?:Hash|Tree|LinkedHash)Map|containsKey|'
    r'java/lang/Integer\.parseInt|java/lang/Double\.parseDouble|'
    r'java/lang/String\.split|java/lang/String\.startsWith|java/lang/String\.endsWith'
)

_HAS_CJK = re.compile(r'[\u3000-\u9fff\uff00-\uffef]')


def has_cjk(s):
    return bool(_HAS_CJK.search(s))


def _u2(d, o):
    return struct.unpack_from('>H', d, o)[0]


def _u4(d, o):
    return struct.unpack_from('>I', d, o)[0]


def _skip_attr(d, o):
    return o + 6 + _u4(d, o + 2)


def _code_attrs(class_bytes):
    """按方法顺序返回 [(名字, 描述符, code_start_offset, code_length, attr_pos)]。
    attr_pos 是 Code 属性 info 的起始位置，便于回写指令字节。"""
    p = jclass.parse(class_bytes)
    cp, raw = p['cp'], p['raw']
    o = p['cp_end'] + 6
    o += 2 + _u2(raw, o) * 2
    o += 2
    for _ in range(_u2(raw, o - 2)):
        o = _skip_attr_member(raw, o)
    mc = _u2(raw, o)
    o += 2
    out = []
    for _ in range(mc):
        ni, di, ac = _u2(raw, o + 2), _u2(raw, o + 4), _u2(raw, o + 6)
        name = cp[ni][1].decode('utf-8')
        desc = cp[di][1].decode('utf-8')
        a = o + 8
        for _ in range(ac):
            an = cp[_u2(raw, a)][1].decode('utf-8')
            if an == 'Code':
                info = a + 6
                out.append((name, desc, info, _u4(raw, a + 2)))
                break
            a = _skip_attr(raw, a)
        o += 8
        for _ in range(ac):
            o = _skip_attr(raw, o)
    return out, p


def _skip_attr_member(d, o):
    n = _u2(d, o + 6)
    o += 8
    for _ in range(n):
        o = _skip_attr(d, o)
    return o


# javap 里「方法块」的起始行（签名以 ; 结尾，随后跟 Code:）
_METHOD_DECL = re.compile(r'^  (?!\s)[\w\s\[\]<>$,\.]*\([\w\s\[\]<>$,\./]*\)'
                          r'(?:\s+throws\s+[\w\.,\s]+)?;$')
_INSN = re.compile(r'^\s*(\d+): (\w+)\s*(.*?)\s*(?:// (.*))?$')


# javap 默认按平台编码（本机是 GBK）输出，中文会被写成 GBK 字节。
# 用 -J-Dstdout.encoding=UTF-8 强制成 UTF-8，避免中文丢成替换字符。
JAVAP_FLAGS = ['-J-Dstdout.encoding=UTF-8', '-p', '-c']


def run_javap(class_names, jar=JAR):
    r = subprocess.run(['javap'] + JAVAP_FLAGS + ['-cp', jar] + class_names,
                       capture_output=True)
    return _decode(r.stdout or r.stderr)


def _decode(b):
    for enc in ('utf-8', 'gbk'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode('utf-8', 'replace')


def parse_sites(class_bytes, class_internal_name):
    """单个 class 的界面站点。"""
    return sites_from_text(run_javap([class_internal_name.replace('/', '.')]),
                           class_bytes)


def split_javap(text):
    """把一次批量 javap 的输出切成 {内部类名: 该类的反汇编文本}。"""
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r'^(?:public |final |abstract |interface |strictfp )*'
                     r'(?:class|interface|enum) (nomanssave[\w/$\.]*)', line)
        if m:
            if cur:
                out[cur] = buf
            # javap 用点号分隔包名，内部名用斜杠
            cur, buf = m.group(1).replace('.', '/'), [line]
        elif cur is not None:
            buf.append(line)
    if cur:
        out[cur] = buf
    return {k: '\n'.join(v) for k, v in out.items()}


def sites_from_text(text, class_bytes):
    """返回 [{method_i, name, desc, offset, cp_index, opcode, text, code_start}]"""
    if not text.strip():
        return []

    # 方法块边界：以两空格缩进、分号结尾，且下一非空行是 "Code:"。
    # （用「后面跟 Code:」来判定，比匹配签名语法稳 —— 静态块 static {}; 、
    #   构造器、带 throws 的签名都能覆盖，而字段声明后面不会跟 Code:）
    lines_all = text.splitlines()
    blocks, cur = [], None
    for i, line in enumerate(lines_all):
        if (re.match(r'^  \S', line) and line.rstrip().endswith(';')):
            j = i + 1
            while j < len(lines_all) and lines_all[j].strip() == '':
                j += 1
            if j < len(lines_all) and lines_all[j].strip() == 'Code:':
                cur = []
                blocks.append(cur)
                continue
        if cur is not None:
            if line.strip() and not line.startswith('  '):
                cur = None            # 出了类体
            else:
                cur.append(line)

    codes, parsed = _code_attrs(class_bytes)
    if len(codes) != len(blocks):
        return None                   # 结构对不上，交给调用方报警
    cp = parsed['cp']

    def str_of(idx):
        """常量池里 idx 若是 String 常量则返回其文本，否则 None。"""
        it = cp[idx] if 0 < idx < len(cp) else None
        if it is None or it[0] != 8:
            return None
        return cp[struct.unpack('>H', it[1])[0]][1].decode('utf-8', 'replace')

    sites = []
    for mi, (lines, (mname, mdesc, info, clen)) in enumerate(zip(blocks, codes)):
        insns = []
        for line in lines:
            m = _INSN.match(line)
            if m:
                insns.append((int(m.group(1)), m.group(2), m.group(3), m.group(4) or ''))
        for k, (off, op, args, comment) in enumerate(insns):
            if op not in ('ldc', 'ldc_w'):
                continue
            m = re.search(r'#(\d+)', args)
            if not m:
                continue
            text = str_of(int(m.group(1)))
            if text is None:
                continue
            # 上下文要同时带助记符和注释：aastore 之类的判别靠助记符
            ctx = '\n'.join(f'{i[1]} {i[3]}' for i in insns[k + 1:k + 7])
            if DATA_CALL.search(ctx):
                continue
            if UI_CALL.search(ctx):
                sites.append({'method_i': mi, 'name': mname, 'desc': mdesc,
                              'offset': off, 'cp_index': int(m.group(1)),
                              'opcode': op, 'text': text,
                              'code_start': info, 'code_len': clen})
    return sites
