"""把 payload 目录 + 启动器拼成一个自解压单文件 exe。

布局：  [Launcher.exe][payload.zip][offset(8)][length(8)]["NMSEDCN1"(8)]
尾部的 trailer 让启动器知道载荷在哪、有多长。
"""
import zipfile, os, struct, time

P = r'E:\a修改器\_work\payload'
Z = r'E:\a修改器\_work\payload.zip'
L = r'E:\a修改器\_work\launcher\Launcher.exe'
OUT = r'E:\a修改器\NMSSaveEditor\NMSSaveEditor-CN.exe'
MAGIC = b'NMSEDCN1'

print('压缩载荷...')
t = time.time()
with zipfile.ZipFile(Z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, dirs, files in os.walk(P):
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, P).replace(os.sep, '/')
            z.write(full, rel)
print(f'  payload.zip {os.path.getsize(Z):,} 字节  ({time.time()-t:.1f}s)')

launcher = open(L, 'rb').read()
offset = len(launcher)
length = os.path.getsize(Z)

with open(OUT, 'wb') as out:
    out.write(launcher)
    with open(Z, 'rb') as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            out.write(b)
    out.write(struct.pack('<qq', offset, length))
    out.write(MAGIC)

print(f'单文件 exe: {OUT}')
print(f'  {os.path.getsize(OUT):,} 字节')
print(f'  (启动器 {offset:,} + 载荷 {length:,} + 尾部 {len(MAGIC)+16})')
