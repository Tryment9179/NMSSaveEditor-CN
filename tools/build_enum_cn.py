"""给枚举 gi / gk 注入 toString() 中文化，并把 CNEnum 辅助类打进 jar。

用法: python build_enum_cn.py [目标jar]

为什么只改 toString()：
  gi/gk 是普通 Java 枚举，常量名（Lush、Predator…）**同时是存档里的标识符**。
  反编译确认过两条路径是分开的 ——
    · 界面显示：cP -> DefaultListCellRenderer -> Enum.toString()
    · 存档读写：cO.c(Object) -> Enum.name()
  所以覆写 toString() 只改显示，name() 保持英文，存档不会被写坏。
"""
import os, sys, zipfile, shutil, struct
import cmod, jclass

WORK = os.path.dirname(os.path.abspath(__file__))
HELPER_SRC = os.path.join(WORK, 'java_out', 'nomanssave', 'CNEnum.class')

# 目标枚举 -> 辅助类里的方法名
ENUMS = {
    'nomanssave/gi.class': 'trGi',      # 生物群系
    'nomanssave/gk.class': 'trGk',      # 生物属种
    'nomanssave/gd.class': 'trGd',      # 种族（常量名须保持英文）
    'nomanssave/gG.class': 'trGg',      # 殖民地属性
    'nomanssave/gl.class': 'trGl',      # 同伴登记簿条目
    'nomanssave/fn.class': 'trFn',      # 游戏模式
    'nomanssave/gr.class': 'trGr',      # 护卫舰类型（字段 name 被 an() 解析用，保留英文）
}


def _gr_raw_name_code(cp):
    """gr.rawName()：返回英文显示名字段 name（给存档写回用，见 gp.c(gr)）。"""
    gr_ci = None
    for i, it in enumerate(cp):
        if it is not None and it[0] == 7:
            ni = struct.unpack('>H', it[1])[0]
            if cp[ni][1] == b'nomanssave/gr':
                gr_ci = i
                break
    if gr_ci is None:
        raise RuntimeError('gr.class 常量池里找不到 nomanssave/gr 类引用')
    fi = None
    for i, it in enumerate(cp):
        if it is not None and it[0] == 9:
            ci, nti = struct.unpack('>HH', it[1])
            if ci == gr_ci:
                ni, di = struct.unpack('>HH', cp[nti][1])
                if cp[ni][1] == b'name' and cp[di][1] == b'Ljava/lang/String;':
                    fi = i
                    break
    if fi is None:
        raise RuntimeError('gr.class 常量池里找不到 name 字段')
    # aload_0; getfield name; areturn
    return bytes([0x2a, 0xb4]) + struct.pack('>H', fi) + bytes([0xb0])


def retarget_gp(data):
    """把 gp.c(gr) 写存档时的 gr.toString() 改成 gr.rawName() —— 存档必须写英文。"""
    p = jclass.parse(data)
    cp = p['cp']
    if cp[-1] is None:
        cp.pop()
    gr_ci = cmod._add_class(cp, 'nomanssave/gr')
    raw_ni = cmod._add_utf8(cp, 'rawName')
    desc_i = cmod._add_utf8(cp, '()Ljava/lang/String;')
    new_nti = len(cp)
    cp.append([12, struct.pack('>HH', raw_ni, desc_i)])
    hits = 0
    for i, it in enumerate(cp):
        if it is not None and it[0] == 10:
            ci, nti = struct.unpack('>HH', it[1])
            if ci == gr_ci:
                ni, di = struct.unpack('>HH', cp[nti][1])
                if cp[ni][1] == b'toString' and cp[di][1] == b'()Ljava/lang/String;':
                    cp[i] = [10, struct.pack('>HH', ci, new_nti)]
                    hits += 1
    return jclass.rebuild(p), hits


def add_and_replace(jar, changes, additions):
    tmp = jar + '.tmp'
    with zipfile.ZipFile(jar) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = changes.get(item.filename) or zin.read(item.filename)
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.compress_type = item.compress_type
            zi.external_attr = item.external_attr
            zout.writestr(zi, data)
        for name, data in additions.items():
            zi = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, data)
    os.replace(tmp, jar)


def main():
    jar = sys.argv[1] if len(sys.argv) > 1 else \
        r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
    helper = open(HELPER_SRC, 'rb').read()

    if not os.path.exists(jar):
        raise SystemExit(f'找不到 {jar}')

    changes = {}
    with zipfile.ZipFile(jar) as z:
        have = set(z.namelist())
        for path, method in ENUMS.items():
            data = z.read(path)
            existing = cmod.list_methods(data)
            if path == 'nomanssave/gr.class':
                # gr 原版自带 toString()，不能追加（会重复方法）—— 替换其方法体，
                # 并追加 rawName() 取英文字段给 gp.c 写存档用
                if ('rawName', '()Ljava/lang/String;') in existing:
                    print(f'  {path}: 已处理过（已有 rawName），跳过')
                    continue
                new = cmod.replace_method_code(
                    data, 'toString', '()Ljava/lang/String;',
                    cmod.toString_delegating('nomanssave/CNEnum', method),
                    max_stack=1, max_locals=1)
                new = cmod.add_method(new, 'rawName', '()Ljava/lang/String;',
                                      _gr_raw_name_code, max_stack=1, max_locals=1)
                changes[path] = new
                print(f'  {path}: 替换 toString() -> CNEnum.{method} + 追加 rawName()  '
                      f'({len(data):,} -> {len(new):,} 字节)')
                continue
            if ('toString', '()Ljava/lang/String;') in existing:
                print(f'  {path}: 已有 toString()，跳过')
                continue
            new = cmod.add_method(data, 'toString', '()Ljava/lang/String;',
                                  cmod.toString_delegating('nomanssave/CNEnum', method),
                                  max_stack=1, max_locals=1)
            changes[path] = new
            print(f'  {path}: 注入 toString() -> CNEnum.{method}  '
                  f'({len(data):,} -> {len(new):,} 字节)')
        # gp.c(gr) 写回 FrigateClass 时从 gr.toString() 改为 gr.rawName()
        gp_path = 'nomanssave/gp.class'
        gp_new, hits = retarget_gp(z.read(gp_path))
        if hits:
            changes[gp_path] = gp_new
            print(f'  {gp_path}: gr.toString() -> gr.rawName() ({hits} 处)')

    adds = {}
    if 'nomanssave/CNEnum.class' not in have:
        adds['nomanssave/CNEnum.class'] = helper
        print(f'  nomanssave/CNEnum.class: 新增 {len(helper):,} 字节')
    else:
        changes['nomanssave/CNEnum.class'] = helper
        print('  nomanssave/CNEnum.class: 已存在，覆盖')

    if not os.path.exists(jar + '.bak'):        # 只保留一份「注入前」的备份
        shutil.copy2(jar, jar + '.bak')
    add_and_replace(jar, changes, adds)
    print(f'\n已写入 {jar}')
    print(f'大小 {os.path.getsize(jar):,} 字节')


if __name__ == '__main__':
    main()
