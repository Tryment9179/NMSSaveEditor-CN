"""在常量池里查找指定字符串出现在哪些类。用法: python find_str.py Health Shield ..."""
import zipfile, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass

JAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
WORDS = sys.argv[1:]

with zipfile.ZipFile(JAR) as z:
    for n in sorted(z.namelist()):
        if not n.endswith('.class'):
            continue
        p = jclass.parse(z.read(n))
        hit = []
        for _, s in jclass.utf8_items(p):
            if s in WORDS:
                hit.append(s)
        if hit:
            print(f'{n:34s} {sorted(set(hit))}')
