"""按翻译表生成汉化 jar。

用法: python build_cn.py [输出路径]
"""
import zipfile, json, os, shutil, sys, collections
import jclass, patch_jar

SRC = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor.jar'
TRANS_FILE = r'E:\a修改器\_work\translations.json'


def build(dst, verbose=True):
    trans = json.load(open(TRANS_FILE, encoding='utf-8'))
    # 防御：翻译表里若有译文为空或与原值相同的，跳过
    trans = {k: v for k, v in trans.items() if v and v != k}

    # 定点替换表：{class路径: {英文: 中文}}
    # 用途：某些字符串「既当界面标签、又当数据字段」（如 "Type"），
    #       全局替换会破坏其数据用法，只能限定在特定 class 内替换。
    local = {}
    lf = os.path.join(os.path.dirname(TRANS_FILE), 'local_translations.json')
    if os.path.exists(lf):
        local = json.load(open(lf, encoding='utf-8'))

    # 排除表：{class: [禁止翻译的字符串]}。
    # 用于枚举常量名 —— 它们会被 Enum.name() 当作存档标识符，
    # 翻了会导致存档读不出、写不对。
    excl = {}
    ef = os.path.join(os.path.dirname(TRANS_FILE), 'exclude.json')
    if os.path.exists(ef):
        excl = {k: set(v) for k, v in
                json.load(open(ef, encoding='utf-8')).items()
                if not k.startswith('_')}

    if verbose:
        print(f'翻译表条目: {len(trans)}（其中定点表覆盖 {len(local)} 个 class）')

    if os.path.abspath(dst) != os.path.abspath(SRC):
        shutil.copy2(SRC, dst)

    changed, stats, per_class = {}, collections.Counter(), collections.Counter()
    with zipfile.ZipFile(SRC) as z:
        names = [n for n in z.namelist()
                 if n.startswith('nomanssave/') and n.endswith('.class')]
        for n in names:
            p = jclass.parse(z.read(n))
            hit = False
            here = local.get(n, {})
            skip = excl.get(n, ())
            for i, s in jclass.utf8_items(p):
                if s in skip:
                    continue
                # 定点表优先于全局表：per-class 的结论比全局猜测更可信
                new = here.get(s) or trans.get(s)
                if new and new != s:
                    jclass.set_utf8(p, i, new)
                    stats[s] += 1
                    hit = True
            if hit:
                changed[n] = jclass.rebuild(p)
                per_class[n] = 1

    if verbose:
        print(f'涉及 class: {len(changed)} 个')
        print(f'实际替换的字符串种类: {len(stats)} / {len(trans)}')
        missing = set(trans) - set(stats)
        if missing:
            print(f'\n⚠ 未匹配到的条目 ({len(missing)} 条):')
            for m in sorted(missing):
                print('   ', repr(m))

    # 主题/资源文件一并注入，避免成品的 FlatLaf.properties 与 theme_final.properties 脱节
    theme_file = os.path.join(os.path.dirname(TRANS_FILE), 'theme_final.properties')
    if os.path.exists(theme_file):
        changed['nomanssave/FlatLaf.properties'] = open(theme_file, 'rb').read()
    patch_jar.update_entries(dst, changed)

    # 自检：每个 class 内部声明的类名必须与它在 jar 里的路径一致。
    # 这一条能挡住"大小写冲突导致内容写错文件"这类致命问题。
    bad = []
    with zipfile.ZipFile(dst) as z:
        got = set(z.namelist())
        missing = set(names) - got
        if missing:
            bad.append(('<丢失条目>', f'{len(missing)} 个'))
        for n in names:
            try:
                cn = jclass.class_name(z.read(n))
            except Exception as e:
                bad.append((n, f'解析失败: {e}'))
                continue
            if cn != n[:-6]:        # 常量池里的类名用 '/' 分隔，与 jar 路径一致
                bad.append((n, cn))
    if bad:
        print(f'\n❌ 自检失败 {len(bad)} 处:')
        for n, c in bad[:10]:
            print(f'    {n} -> {c}')
        raise SystemExit('打包结果不可信，已中止')
    if verbose:
        print('✓ 自检通过：所有 class 内容与文件名一致')
        print(f'\n已生成: {dst}')
        print(f'大小: {os.path.getsize(dst):,} 字节')
    return stats


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else r'E:\a修改器\_work\cn_test.jar'
    build(out)
