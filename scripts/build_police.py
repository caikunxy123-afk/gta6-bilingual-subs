# -*- coding: utf-8 -*-
"""警频（police）台词：去重 → 按首字母分卷 → 生成可跳转的分册网页。

数据源：官方 v2.2.5 四库版包内 .distribution/police/unified.subtitles.zh-Hans.sqlite.zst
"""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(description="警频台词去重、分卷，生成可跳转的分册站点")
ap.add_argument("--data", default=str(ROOT / "data" / "official" / "GameSub"),
                help="GameSub 数据目录")
ap.add_argument("--out", default=str(ROOT / "out" / "police"), help="输出目录")
ARGS = ap.parse_args()
DB = Path(ARGS.data) / ".distribution/police/unified.subtitles.zh-Hans.sqlite"
OUT = Path(ARGS.out)
OUT.mkdir(parents=True, exist_ok=True)
TPL = (ROOT / "scripts" / "police_page.html").read_text(encoding="utf-8")
IDX = (ROOT / "scripts" / "police_index.html").read_text(encoding="utf-8")

PER_PAGE = 40000
SPK = ["Central/heli dispatch", "", "空中警用扩音", "机场塔台"]
SPK_CN = ["调度中心", "无标注", "空中扩音", "机场塔台"]
ORDER = ["num", "sym"] + [chr(c) for c in range(ord("A"), ord("Z") + 1)] + ["zh"]
LABEL = {"num": "0–9", "sym": "符号", "zh": "中文"}


def bucket(src):
    ch = src[0] if src else ""
    if ch.isascii() and ch.isalpha():
        return ch.upper()
    if ch.isdigit():
        return "num"
    if ch.isascii():
        return "sym"
    if not ch:
        return "zh"
    return "zh"


def load():
    con = sqlite3.connect(DB)
    seen, rows = set(), []
    for src, zh, spk, b in con.execute("SELECT src,zh,speaker,b FROM subtitle_cue"):
        k = (src, zh)
        if k in seen:
            continue
        seen.add(k)
        rows.append((src, zh, spk or "", b or 0.0))
    rows.sort(key=lambda r: (r[0].lower(), r[0]))
    return rows


def main():
    rows = load()
    total = len(rows)
    buckets = {}
    for r in rows:
        buckets.setdefault(bucket(r[0]), []).append(r)

    # 先把所有卷、所有册算清楚，再生成页面（避免导航条引用到尚未生成的卷）
    books = []
    for key in ORDER:
        items = buckets.get(key)
        if not items:
            continue
        books.append({"key": key, "label": LABEL.get(key, key), "n": len(items),
                      "vols": [items[i:i + PER_PAGE] for i in range(0, len(items), PER_PAGE)]})

    strip = "".join(
        f'<a href="{b["key"].lower()}-1.html" data-k="{b["key"]}">{b["label"]}</a>'
        for b in books)

    for b in books:
        key, label, vols = b["key"], b["label"], b["vols"]
        for vi, vol in enumerate(vols, 1):
            cues = []
            for src, zh, spk, d in vol:
                si = SPK.index(spk) if spk in SPK else 1
                cues.append([src, zh, round(d, 1), si])
            data = {"key": key, "label": label, "vol": vi, "vols": len(vols),
                    "total": total, "from": (vi - 1) * PER_PAGE + 1,
                    "to": (vi - 1) * PER_PAGE + len(vol), "cues": cues}
            prev = f"{key.lower()}-{vi-1}.html" if vi > 1 else ""
            nxt = f"{key.lower()}-{vi+1}.html" if vi < len(vols) else ""
            html = (TPL
                    .replace("__TITLE__", f'警频台词 · {label} 卷 第 {vi} 册')
                    .replace("__LABEL__", label)
                    .replace("__VOL__", str(vi))
                    .replace("__VOLS__", str(len(vols)))
                    .replace("__FROM__", f"{data['from']:,}")
                    .replace("__TO__", f"{data['to']:,}")
                    .replace("__TOTAL__", f"{total:,}")
                    .replace("__PREVCLS__", "" if prev else "dis")
                    .replace("__NEXTCLS__", "" if nxt else "dis")
                    .replace("__PREV__", prev or "#")
                    .replace("__NEXT__", nxt or "#")
                    .replace("__STRIP__", strip)
                    .replace("__DATA__", json.dumps(data, ensure_ascii=False,
                                                    separators=(",", ":")).replace("</", "<\\/")))
            html = html.replace(f'<a href="{key.lower()}-1.html" data-k="{key}">',
                                f'<a class="on" href="{key.lower()}-1.html" data-k="{key}">')
            (OUT / f"{key.lower()}-{vi}.html").write_text(html, encoding="utf-8")

    # 目录页
    cards = "".join(
        f'<a class="card" href="{b["key"].lower()}-1.html">'
        f'<span class="ch">{b["label"]}</span>'
        f'<span class="cn">{b["n"]:,}</span>'
        f'<span class="cv">{len(b["vols"])} 册</span></a>'
        for b in books)
    idx = (IDX
           .replace("__TOTAL__", f"{total:,}")
           .replace("__BOOKS__", str(len(books)))
           .replace("__VOLS__", str(sum(len(b["vols"]) for b in books)))
           .replace("__CARDS__", cards))
    (OUT / "index.html").write_text(idx, encoding="utf-8")

    size = sum(f.stat().st_size for f in OUT.glob("*.html"))
    print(f"books={len(books)} pages={sum(len(b['vols']) for b in books)} "
          f"cues={total:,} total={size/1048576:.1f}MB")
    for b in books:
        print(f"  {b['label']:<8} {b['n']:>8,}  {len(b['vols'])} 册")


if __name__ == "__main__":
    main()
