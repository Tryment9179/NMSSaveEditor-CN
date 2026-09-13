"""在常量池里查找精确字符串/描述符，定位调用方。
用法: python find_desc.py "(Lnomanssave/X;)Lnomanssave/cN;"
"""
import zipfile, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jclass

JAR = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.jar'
NEEDLE = sys.argv[1]

with zipfile.ZipFile(JAR) as z:
    for n in z.namelist():
        if not n.endswith('.class'):
            continue
        p = jclass.parse(z.read(n))
        for _, s in jclass.utf8_items(p):
            if NEEDLE in s:
                print(n, '|', s)
                break
