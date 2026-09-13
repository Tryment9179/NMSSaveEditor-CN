"""找出所有引用了指定 class 的类。用法: python find_refs.py nomanssave/gi"""
import zipfile, os, sys, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass

JAR = sys.argv[2] if len(sys.argv) > 2 else r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
TARGET = sys.argv[1]

with zipfile.ZipFile(JAR) as z:
    for n in z.namelist():
        if not n.endswith('.class'):
            continue
        p = jclass.parse(z.read(n))
        for _, s in jclass.utf8_items(p):
            if s == TARGET or s.endswith('/' + TARGET.rsplit('/', 1)[-1] + ';') and TARGET in s:
                print(n, '|', s)
                break
