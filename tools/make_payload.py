"""组装分发包内容（app/ + runtime/），供 build_exe.py 打包。

用法:
    python make_payload.py <汉化后的jar> <jlink运行时目录> [输出目录]

jlink 运行时可以这样生成（jdk.unsupported 是必需的，程序用了 sun.misc.Unsafe）:
    jlink --add-modules java.base,java.desktop,java.logging,java.prefs,java.xml,
            java.datatransfer,java.naming,java.sql,java.scripting,java.compiler,
            jdk.unsupported
          --strip-debug --no-header-files --no-man-pages --compress=zip-6 --output rt
"""
import os, sys, shutil

def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    jar, rt = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else 'payload'

    for p in (jar, rt):
        if not os.path.exists(p):
            print('找不到:', p)
            return 1

    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, 'app'))
    shutil.copy2(jar, os.path.join(out, 'app', 'NMSSaveEditor-CN.jar'))
    shutil.copytree(rt, os.path.join(out, 'runtime'))

    tot = sum(os.path.getsize(os.path.join(r, f))
              for r, _, fs in os.walk(out) for f in fs)
    print(f'{out}/ 组装完成: {tot:,} 字节')
    print('接着跑: python build_exe.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
