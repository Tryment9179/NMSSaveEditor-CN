"""Java class 文件常量池读写库。

核心原理：class 文件里对常量池的引用全部是**索引**（不是字节偏移），
所以修改某个 CONSTANT_Utf8 项的内容长度、让后续字节整体顺延，是安全的。
这使得"英文 -> 中文"这种变长替换成为可能，无需重新编译。
"""
import struct


def _u2(d, o):
    return struct.unpack_from('>H', d, o)[0]


def parse(data):
    """返回 dict: {cp: [...], cp_end: int, raw: bytes}"""
    if data[:4] != b'\xca\xfe\xba\xbe':
        raise ValueError('不是 class 文件')
    cpc = _u2(data, 8)
    off = 10
    cp = [None] * cpc          # cp[0] 恒为 None
    i = 1
    while i < cpc:
        tag = data[off]
        off += 1
        if tag == 1:                      # Utf8
            ln = _u2(data, off)
            off += 2
            cp[i] = [1, data[off:off + ln]]
            off += ln
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            cp[i] = [tag, data[off:off + 4]]
            off += 4
        elif tag in (5, 6):               # Long / Double 占两个槽
            cp[i] = [tag, data[off:off + 8]]
            off += 8
            i += 1                        # cp[i] 保持 None 占位
        elif tag in (7, 8, 16, 19, 20):
            cp[i] = [tag, data[off:off + 2]]
            off += 2
        elif tag == 15:                   # MethodHandle
            cp[i] = [tag, data[off:off + 3]]
            off += 3
        else:
            raise ValueError(f'未知常量池 tag={tag} @ offset {off - 1}')
        i += 1
    return {'cp': cp, 'cp_end': off, 'raw': data}


def rebuild(parsed):
    """按当前 cp 内容重新拼出完整 class 字节（支持变长）。"""
    cp, raw = parsed['cp'], parsed['raw']
    out = bytearray(raw[:10])             # magic/minor/major/constant_pool_count
    # 常量池可能被追加过项（如改 Methodref 目标），count 必须用当前长度重写
    out[8:10] = struct.pack('>H', len(cp) if cp else 0)
    for i in range(1, len(cp)):
        item = cp[i]
        if item is None:
            continue
        tag, payload = item
        if tag == 1:
            out.append(1)
            out += struct.pack('>H', len(payload))
            out += payload
        else:
            out.append(tag)
            out += payload
    out += raw[parsed['cp_end']:]
    return bytes(out)


def utf8_items(parsed):
    """产出 (常量池索引, 解码后的字符串) —— 只含 Utf8 项。"""
    for i, item in enumerate(parsed['cp']):
        if item is not None and item[0] == 1:
            try:
                yield i, item[1].decode('utf-8')
            except UnicodeDecodeError:
                yield i, item[1].decode('utf-8', 'replace')


def set_utf8(parsed, index, new_text):
    """把某个 Utf8 项替换成新文本（长度可变）。"""
    item = parsed['cp'][index]
    assert item is not None and item[0] == 1, f'cp[{index}] 不是 Utf8'
    item[1] = new_text.encode('utf-8')


def utf8_bytes_len(text):
    return len(text.encode('utf-8'))


def class_name(data):
    """读出 class 内部声明的类名（用于校验"内容与文件名是否一致"）。"""
    p = parse(data)
    off = p['cp_end'] + 2          # 跳过 access_flags
    this_idx = struct.unpack_from('>H', data, off)[0]
    item = p['cp'][this_idx]
    assert item is not None and item[0] == 7, f'this_class 不是 Class 项: {item}'
    name_idx = struct.unpack_from('>H', item[1], 0)[0]
    return p['cp'][name_idx][1].decode('utf-8')


if __name__ == '__main__':
    import sys
    p = parse(open(sys.argv[1], 'rb').read())
    n = sum(1 for _ in utf8_items(p))
    back = rebuild(p)
    print(f'cp 项数={len(p["cp"])} utf8={n} cp_end={p["cp_end"]} '
          f'原始={len(p["raw"])} 重建={len(back)} 一致={p["raw"] == back}')
