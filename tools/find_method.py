"""查找调用了指定方法（描述符片段）的类。用法: python find_method.py setLookAndFeel"""
import zipfile, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass

JAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
NEEDLE = sys.argv[1]

with zipfile.ZipFile(JAR) as z:
    for n in sorted(z.namelist()):
        if not n.endswith('.class'):
            continue
        p = jclass.parse(z.read(n))
        for _, s in jclass.utf8_items(p):
            if NEEDLE in s:
                print(f'{n:34s} {s}')
                break
