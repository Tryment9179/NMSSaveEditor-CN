"""给枚举 gi / gk 注入 toString() 中文化，并把 CNEnum 辅助类打进 jar。

用法: python build_enum_cn.py [目标jar]

为什么只改 toString()：
  gi/gk 是普通 Java 枚举，常量名（Lush、Predator…）**同时是存档里的标识符**。
  反编译确认过两条路径是分开的 ——
    · 界面显示：cP -> DefaultListCellRenderer -> Enum.toString()
    · 存档读写：cO.c(Object) -> Enum.name()
  所以覆写 toString() 只改显示，name() 保持英文，存档不会被写坏。
"""
import os, sys, zipfile, shutil
import cmod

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
}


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
            if ('toString', '()Ljava/lang/String;') in existing:
                print(f'  {path}: 已有 toString()，跳过')
                continue
            new = cmod.add_method(data, 'toString', '()Ljava/lang/String;',
                                  cmod.toString_delegating('nomanssave/CNEnum', method),
                                  max_stack=1, max_locals=1)
            changes[path] = new
            print(f'  {path}: 注入 toString() -> CNEnum.{method}  '
                  f'({len(data):,} -> {len(new):,} 字节)')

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
