# -*- coding: utf-8 -*-
"""从官方 Veyra 2.2.5 RadioSub 分卷包里，用 HTTP Range 只取出字幕库条目。

不下载 3 GB 整包：先取中央目录，再按 local header 偏移定点拉取所需条目。
"""
import argparse
import struct
import urllib.request
import zlib
from pathlib import Path

BASE = "https://github.com/Likely7/Veyra-NRVideo/releases/download/v2.2.5/"
PARTS_NVIDIA = ["Veyra-2.2.5-NVIDIA-win64-portable-RadioSub.zip.001",
                "Veyra-2.2.5-NVIDIA-win64-portable-RadioSub.zip.002"]
PARTS_AMD = ["Veyra-2.2.5-AMD-win64-portable-RadioSub.zip.001",
             "Veyra-2.2.5-AMD-win64-portable-RadioSub.zip.002"]

_ap = argparse.ArgumentParser(description="从官方 Veyra 分卷包中定点提取字幕库文件")
_ap.add_argument("--amd", action="store_true", help="改用 AMD 分卷包（默认 NVIDIA）")
_ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data" / "official"),
                 help="输出目录")
_ARGS = _ap.parse_args()
PARTS = PARTS_AMD if _ARGS.amd else PARTS_NVIDIA
OUT = Path(_ARGS.out)
OUT.mkdir(parents=True, exist_ok=True)

WANT = [
    "GameSub/npc/subtitles.zh-Hans.sqlite",
    "GameSub/npc/conversations.json",
    "GameSub/music/subtitles.zh-Hans.sqlite",
    "GameSub/music/tracks.sqlite",
    "GameSub/radio/subtitles.zh-Hans.sqlite",
    "GameSub/.distribution/resources.json",
    "GameSub/radio/tracks.sqlite",
    "GameSub/npc/fingerprints.sqlite",
    "GameSub/.distribution/police/unified.subtitles.zh-Hans.sqlite.zst",
]


def head_size(url):
    r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"))
    return int(r.headers["Content-Length"])


def fetch(part_idx, off, length, tries=4):
    url = BASE + PARTS[part_idx]
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={off}-{off+length-1}"})
            with urllib.request.urlopen(req) as r:
                buf = r.read()
            if len(buf) == length:
                return buf
            print(f"  ! short read {len(buf)}/{length}, retry {k+1}")
        except Exception as e:
            print(f"  ! {e}, retry {k+1}")
    raise RuntimeError("range fetch failed")


def main():
    s1 = head_size(BASE + PARTS[0])
    s2 = head_size(BASE + PARTS[1])
    total = s1 + s2
    print(f"part1={s1} part2={s2} total={total/2**30:.2f} GiB")

    # 中央目录位置：从 .002 尾部找 EOCD
    tail_len = 1 << 18
    tail = fetch(1, s2 - tail_len, tail_len)
    i = tail.rfind(b"PK\x05\x06")
    _, _, _, _, nrec, cd_size, cd_off, _ = struct.unpack("<IHHHHIIH", tail[i:i + 22])
    print(f"entries={nrec} cd_off={cd_off} cd_size={cd_size}")

    def rd(off, ln):
        """跨分卷读取。"""
        out = b""
        while ln > 0:
            if off < s1:
                take = min(ln, s1 - off)
                out += fetch(0, off, take)
            else:
                take = min(ln, s2 - (off - s1))
                out += fetch(1, off - s1, take)
            off += take
            ln -= take
        return out

    def zip64(extra, need):
        """解析 ZIP64 扩展字段，按占位顺序返回 64 位值。"""
        p, vals = 0, []
        while p + 4 <= len(extra):
            tag, sz = struct.unpack("<HH", extra[p:p + 4])
            if tag == 1:
                body = extra[p + 4:p + 4 + sz]
                for k in range(0, len(body) - 7, 8):
                    vals.append(struct.unpack("<Q", body[k:k + 8])[0])
                break
            p += 4 + sz
        return vals

    cd = rd(cd_off, cd_size)
    ents, p = {}, 0
    while p < len(cd) - 4 and cd[p:p + 4] == b"PK\x01\x02":
        h = struct.unpack("<IHHHHHHIIIHHHHHII", cd[p:p + 46])
        fnl, efl, fcl = h[10], h[11], h[12]
        name = cd[p + 46:p + 46 + fnl].decode("utf-8")
        extra = cd[p + 46 + fnl:p + 46 + fnl + efl]
        usize, csize, lho = h[9], h[8], h[16]
        if 0xFFFFFFFF in (usize, csize, lho):
            vals = zip64(extra, 3)
            it = iter(vals)
            if usize == 0xFFFFFFFF:
                usize = next(it)
            if csize == 0xFFFFFFFF:
                csize = next(it)
            if lho == 0xFFFFFFFF:
                lho = next(it)
        ents[name] = dict(meth=h[4], csize=csize, usize=usize, crc=h[7], lho=lho)
        p += 46 + fnl + efl + fcl

    for want in WANT:
        key = next((k for k in ents if k.endswith(want)), None)
        if not key:
            print("MISS", want)
            continue
        e = ents[key]
        lh = rd(e["lho"], 30)
        fnl, efl = struct.unpack("<HH", lh[26:30])
        start = e["lho"] + 30 + fnl + efl
        blob = rd(start, e["csize"])
        if e["meth"] == 0:
            raw = blob
        elif e["meth"] == 8:
            raw = zlib.decompress(blob, -15)
        else:
            print("SKIP method", e["meth"], key)
            continue
        ok = (zlib.crc32(raw) & 0xFFFFFFFF) == e["crc"] and len(raw) == e["usize"]
        dst = OUT / want
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        print(f"{'OK ' if ok else 'BAD'} {want:<46} {e['usize']/2**20:>7.1f} MB  crc={'match' if ok else 'MISMATCH'}")


if __name__ == "__main__":
    main()
