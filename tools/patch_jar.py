"""jar 内 class 的定点替换。

⚠ 关键：整个 jar 有 208 组"仅大小写不同"的 class 名（A.class 与 a.class 并存）。
Windows 文件系统不区分大小写，任何"解压到磁盘再打包"的做法都会让它们互相覆盖，
导致 NoClassDefFoundError (wrong name)。所以这里全程在内存里操作 zip，绝不落盘。
"""
import zipfile, os


def list_classes(jar):
    with zipfile.ZipFile(jar) as z:
        return [n for n in z.namelist()
                if n.startswith('nomanssave/') and n.endswith('.class')]


def read_entry(jar, name):
    with zipfile.ZipFile(jar) as z:
        return z.read(name)


def update_entries(jar, mapping):
    """mapping: {jar 内路径: 新字节}，其余条目原样复制。内存中重建后原子替换。"""
    tmp = str(jar) + '.tmp'
    with zipfile.ZipFile(jar) as zin, \
         zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = mapping.get(item.filename)
            if data is None:
                data = zin.read(item.filename)
            # 保留原条目的压缩方式与元数据（含日期），只换内容
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.compress_type = item.compress_type
            zi.external_attr = item.external_attr
            zi.internal_attr = item.internal_attr
            zi.create_system = item.create_system
            zout.writestr(zi, data)
    os.replace(tmp, jar)
