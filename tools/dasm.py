"""反编译指定 class 到 UTF-8 文本。用法: python dasm.py nomanssave.X [输出名]"""
import subprocess, os, sys

JAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
WORK = os.path.dirname(os.path.abspath(__file__))


def get(name, jar=JAR):
    r = subprocess.run(['javap', '-p', '-c', '-constants', '-cp', jar, name],
                       capture_output=True)
    b = r.stdout or r.stderr
    for enc in ('utf-8', 'gbk', 'latin-1'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode('utf-8', 'replace')


if __name__ == '__main__':
    name = sys.argv[1]
    out = os.path.join(WORK, (sys.argv[2] if len(sys.argv) > 2 else name) + '.txt')
    txt = get(name)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{name} -> {out}  ({len(txt.splitlines())} 行)')
