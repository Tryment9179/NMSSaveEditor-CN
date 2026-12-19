"""在 class 文件里追加方法。

用途：给枚举 gi / gk 加一个 toString() 覆写，把界面显示名换成中文，
而 name() 保持英文（存档读写走 name()，不受影响）。

原理与 jclass 一致：常量池引用都是索引，所以「追加」常量池项不会动到既有索引。
新增方法的字节码是纯直线、无分支、无异常表 —— 因此无需 StackMapTable，
这是把验证风险压到最低的关键。
"""
import struct
import jclass


def _u2(d, o):
    return struct.unpack_from('>H', d, o)[0]


def _u4(d, o):
    return struct.unpack_from('>I', d, o)[0]


def _skip_attr(d, o):
    return o + 6 + _u4(d, o + 2)


def _skip_member(d, o):
    """跳过 access/name/desc + 属性表。"""
    n = _u2(d, o + 6)
    o += 8
    for _ in range(n):
        o = _skip_attr(d, o)
    return o


def _add_utf8(cp, text):
    b = text.encode('utf-8')
    for i, it in enumerate(cp):
        if it is not None and it[0] == 1 and it[1] == b:
            return i
    cp.append([1, b])
    return len(cp) - 1


def _add_class(cp, internal):
    ni = _add_utf8(cp, internal)
    for i, it in enumerate(cp):
        if it is not None and it[0] == 7 and _u2(it[1], 0) == ni:
            return i
    cp.append([7, struct.pack('>H', ni)])
    return len(cp) - 1


def _add_methodref(cp, cls, name, desc):
    ci = _add_class(cp, cls)
    ni = _add_utf8(cp, name)
    di = _add_utf8(cp, desc)
    nti = None
    for i, it in enumerate(cp):
        if it is not None and it[0] == 12 and _u2(it[1], 0) == ni and _u2(it[1], 2) == di:
            nti = i
            break
    if nti is None:
        cp.append([12, struct.pack('>HH', ni, di)])
        nti = len(cp) - 1
    for i, it in enumerate(cp):
        if it is not None and it[0] == 10 and _u2(it[1], 0) == ci and _u2(it[1], 2) == nti:
            return i
    cp.append([10, struct.pack('>HH', ci, nti)])
    return len(cp) - 1


def list_methods(class_bytes):
    """返回 [(名字, 描述符)]，用于查重。"""
    p = jclass.parse(class_bytes)
    cp, raw = p['cp'], p['raw']
    o = p['cp_end'] + 6
    o += 2 + _u2(raw, o) * 2                 # interfaces
    o += 2
    for _ in range(_u2(raw, o - 2)):          # fields
        o = _skip_member(raw, o)
    mc = _u2(raw, o)
    o += 2
    out = []
    for _ in range(mc):
        ni, di = _u2(raw, o + 2), _u2(raw, o + 4)
        out.append((cp[ni][1].decode('utf-8'), cp[di][1].decode('utf-8')))
        o = _skip_member(raw, o)
    return out


def add_method(class_bytes, name, desc, code_builder, max_stack, max_locals,
               access=0x0001):
    """追加一个方法。code_builder(cp) 在常量池就绪后生成字节码，返回新 class 字节。"""
    p = jclass.parse(class_bytes)
    cp, raw, cp_end = p['cp'], p['raw'], p['cp_end']
    if cp[-1] is None:                       # 末尾若是 Long/Double 的占位槽
        cp.pop()

    name_i = _add_utf8(cp, name)
    desc_i = _add_utf8(cp, desc)
    code_i = _add_utf8(cp, 'Code')
    code = code_builder(cp)

    code_attr = (struct.pack('>HHI', max_stack, max_locals, len(code)) + code
                 + struct.pack('>HH', 0, 0))            # 异常表为空
    method = (struct.pack('>HHHH', access, name_i, desc_i, 1)
              + struct.pack('>HI', code_i, len(code_attr)) + code_attr)

    o = cp_end + 6                           # 跳过 access/this/super
    ic = _u2(raw, o)
    o += 2 + ic * 2
    fc = _u2(raw, o)
    o += 2
    for _ in range(fc):
        o = _skip_member(raw, o)
    methods_start = o
    mc = _u2(raw, o)
    o += 2
    for _ in range(mc):
        o = _skip_member(raw, o)
    methods_end = o

    out = bytearray(raw[:8]) + struct.pack('>H', len(cp))
    for it in cp[1:]:
        if it is None:
            continue
        tag, payload = it
        out.append(tag)
        if tag == 1:
            out += struct.pack('>H', len(payload))
        out += payload
    # 注意：要从 cp_end 开始，包含 access_flags/this_class/super_class/interfaces
    out += raw[cp_end:methods_start]
    out += struct.pack('>H', mc + 1)
    out += raw[methods_start + 2:methods_end]
    out += method
    out += raw[methods_end:]
    return bytes(out)


def replace_method_code(class_bytes, name, desc, code_builder, max_stack, max_locals):
    """替换已有方法的方法体代码（用于 gr.toString() 这种原版已自带 toString 的方法）。

    新代码同样只允许纯直线无分支、无异常表，不需要 StackMapTable。
    """
    p = jclass.parse(class_bytes)
    cp, raw, cp_end = p['cp'], p['raw'], p['cp_end']
    if cp[-1] is None:
        cp.pop()
    code = code_builder(cp)
    code_payload = (struct.pack('>HHI', max_stack, max_locals, len(code)) + code
                    + struct.pack('>HH', 0, 0))

    o = cp_end + 6
    ic = _u2(raw, o)
    o += 2 + ic * 2
    fc = _u2(raw, o)
    o += 2
    for _ in range(fc):
        o = _skip_member(raw, o)
    methods_start = o
    mc = _u2(raw, o)
    o += 2
    code_i = None
    out_methods = bytearray()
    found = False
    for _ in range(mc):
        acc, ni, di, ac = struct.unpack_from('>HHHH', raw, o)
        o += 8
        mname = cp[ni][1].decode('utf-8')
        mdesc = cp[di][1].decode('utf-8')
        attrs = []
        for _ in range(ac):
            ai, alen = struct.unpack_from('>HI', raw, o)
            payload = raw[o + 6:o + 6 + alen]
            o += 6 + alen
            attrs.append((ai, payload))
        if mname == name and mdesc == desc:
            found = True
            if code_i is None:
                code_i = _add_utf8(cp, 'Code')
            attrs = [(code_i, code_payload) if cp[ai][1] == b'Code' else (ai, payload)
                     for ai, payload in attrs]
        out_methods += struct.pack('>HHHH', acc, ni, di, len(attrs))
        for ai, payload in attrs:
            out_methods += struct.pack('>HI', ai, len(payload)) + payload
    if not found:
        raise RuntimeError(f'找不到方法 {name}{desc}')

    out = bytearray(raw[:8]) + struct.pack('>H', len(cp))
    for it in cp[1:]:
        if it is None:
            continue
        tag, payload = it
        out.append(tag)
        if tag == 1:
            out += struct.pack('>H', len(payload))
        out += payload
    out += raw[cp_end:methods_start]
    out += struct.pack('>H', mc)
    out += out_methods
    out += raw[o:]
    return bytes(out)


def toString_delegating(helper_cls, helper_method):
    """生成 code_builder：return Helper.method(this.name());"""
    def build(cp):
        enum_name = _add_methodref(cp, 'java/lang/Enum', 'name', '()Ljava/lang/String;')
        helper = _add_methodref(cp, helper_cls, helper_method,
                                '(Ljava/lang/String;)Ljava/lang/String;')
        return (bytes([0x2a, 0xb6]) + struct.pack('>H', enum_name)
                + bytes([0xb8]) + struct.pack('>H', helper)
                + bytes([0xb0]))                       # areturn
    return build
