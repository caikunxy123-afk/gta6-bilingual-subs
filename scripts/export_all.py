# -*- coding: utf-8 -*-
"""从官方 Veyra 2.2.5 RadioSub 包中提取的三套库，导出为网页数据 + CSV。

数据源（全部取自官方 Release v2.2.5 的 RadioSub 分卷包，CRC 校验通过）：
  radio/tracks.sqlite + radio/subtitles.zh-Hans.sqlite
  music/tracks.sqlite + music/subtitles.zh-Hans.sqlite
  npc/fingerprints.sqlite + npc/subtitles.zh-Hans.sqlite
"""
import argparse
import csv
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    ap = argparse.ArgumentParser(
        description="把 radio / music / npc 三套字幕库导出为网页数据（data_*.js）与 CSV")
    ap.add_argument("--data", default=str(ROOT / "data" / "official" / "GameSub"),
                    help="GameSub 数据目录（含 radio/ music/ npc/）")
    ap.add_argument("--out", default=str(ROOT / "out"), help="输出目录")
    return ap.parse_args()


ARGS = parse_args()
GS = Path(ARGS.data)
OUT = Path(ARGS.out)
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- radio
RADIO_CATS = ["播客", "DJ串词", "新闻", "广告", "台标过场"]
IDENT = {"ident", "ident_night", "ident_b", "showintro", "showintro_night",
         "showintro_dj2", "intro", "outro", "showoutro", "showoutro_night"}
KIND_CN = {
    "ident": "台标", "ident_night": "夜间台标", "ident_b": "台标", "intro": "开场",
    "outro": "收尾", "showintro": "节目开场", "showintro_night": "节目开场",
    "showintro_dj2": "节目开场", "showoutro": "节目收尾", "showoutro_night": "节目收尾",
    "dj_banter": "DJ 闲聊", "dj_banter_night": "夜间闲聊", "dj_banter_story": "DJ 讲故事",
    "dj_banter_from_ads": "广告后闲聊", "dj_banter_from_news": "新闻后闲聊",
    "talk": "口播", "talk_night": "夜间口播", "speech": "播音", "segment": "栏目段落",
    "to_news": "转新闻", "to_ads": "转广告",
}


def classify_radio(title):
    parts = [p.strip() for p in title.split("·")]
    if title.startswith("广告"):
        return "广告", "电台广告", ""
    if title.startswith("新闻"):
        return "新闻", "Weazel News", "新闻 " + title.split("·")[0].replace("新闻", "").strip()
    if len(parts) == 1:
        return "播客", title, "完整节目"
    if len(parts) == 2:
        show = re.sub(r"_第\d+集.*$", "", parts[0]).strip()
        m = re.search(r"_第(\d+)集", parts[0])
        sub = ("第 %s 集" % m.group(1)) if m else "节目"
        if parts[1]:
            sub += " · " + parts[1]
        return "播客", show, sub
    station, kind = parts[0], parts[1]
    if kind in IDENT:
        return "台标过场", station, KIND_CN.get(kind, "台标")
    return "DJ串词", station, KIND_CN.get(kind, "歌曲串词 · " + kind.replace("_", " ").title())


def load_radio():
    con = sqlite3.connect(GS / "radio/tracks.sqlite")
    subs = sqlite3.connect(GS / "radio/subtitles.zh-Hans.sqlite")
    meta = dict(subs.execute("SELECT key,value FROM meta"))
    tracks = {r[0]: r for r in con.execute("SELECT id,title,duration FROM tracks")}
    cues = {}
    for aid, a, b, src, zh in subs.execute(
            "SELECT audio_id,a,b,src,zh FROM subtitle_cue ORDER BY audio_id,a"):
        cues.setdefault(aid, []).append([round(a, 2), round(b, 2), src or "", zh or "", ""])
    secs, groups, gidx = [], [], {}
    for aid, rows in cues.items():
        t = tracks.get(aid)
        if not t:
            continue
        title, dur = t[1], t[2] or 0.0
        cat, group, sub = classify_radio(title)
        if group not in gidx:
            gidx[group] = len(groups)
            groups.append({"name": group, "cat": cat})
        secs.append([gidx[group], RADIO_CATS.index(cat), group, sub, round(dur, 1), rows, aid])
    secs.sort(key=lambda s: (s[1], s[2], s[3]))
    return dict(cats=RADIO_CATS, groups=groups, sections=secs,
                edition=meta.get("subtitle_revision", ""),
                source="GameSub 电台库 · radio/subtitles.zh-Hans.sqlite")


# ---------------------------------------------------------------- lyrics
def load_lyrics():
    con = sqlite3.connect(GS / "music/tracks.sqlite")
    subs = sqlite3.connect(GS / "music/subtitles.zh-Hans.sqlite")
    meta = dict(subs.execute("SELECT key,value FROM meta"))
    cues = {}
    for aid, a, b, src, zh in subs.execute(
            "SELECT audio_id,a,b,src,zh FROM subtitle_cue ORDER BY audio_id,a"):
        cues.setdefault(aid, []).append([round(a, 2), round(b, 2), src or "", zh or "", ""])
    raw = []
    for tid, title, dur, info in con.execute("SELECT id,title,duration,info FROM tracks"):
        rows = cues.get(tid)
        if not rows:
            continue
        d = json.loads(info or "{}")
        song = d.get("display_title") or (title.split(" — ")[0] if " — " in title else title)
        artist = d.get("artist") or (title.split(" — ")[1] if " — " in title else "未知艺人")
        raw.append((artist, 1 if d.get("instrumental") else 0, song, round(dur or 0, 1), rows))
    raw.sort(key=lambda x: (x[0], x[2]))
    groups, gidx, secs = [], {}, []
    for artist, cat, song, dur, rows in raw:
        if artist not in gidx:
            gidx[artist] = len(groups)
            groups.append({"name": artist, "cat": "艺人"})
        secs.append([gidx[artist], cat, song, "— " + artist, dur, rows])
    return dict(cats=["有歌词", "纯音乐"], groups=groups, sections=secs,
                edition=meta.get("subtitle_revision", ""),
                source="GameSub 歌曲字幕库 · music/subtitles.zh-Hans.sqlite")


# ---------------------------------------------------------------- npc
NPC_CATS = ["短句往返", "双向及群体场景分段", "未配对及场景发言素材",
            "单方长篇", "遛狗", "街头成对步行"]
KIND_NPC = {
    "short_pairing_example": "短句往返示例",
    "structured_pairing_example": "多角色对话",
    "unpaired_variant_pack": "未配对素材",
    "monologue_asset_group": "单人独白",
    "phone_event_sequence": "电话事件",
    "independent_clip": "独立片段",
    "explicit_solo_parts": "独白分段",
}


def pretty(name):
    s = re.sub(r"^NPC\s*·\s*", "", name)
    s = re.sub(r"^voice_[0-9a-f]{6,}__", "", s)
    s = s.replace("__", " · ").replace("_", " ")
    return s.strip()


def load_npc():
    fp = sqlite3.connect(GS / "npc/fingerprints.sqlite")
    sub = sqlite3.connect(GS / "npc/subtitles.zh-Hans.sqlite")
    meta = dict(sub.execute("SELECT key,value FROM meta"))
    n2id = dict(fp.execute("SELECT n,id FROM tracks"))
    flat = {}
    for aid, a, b, src, zh in sub.execute(
            "SELECT audio_id,a,b,src,zh FROM subtitle_cue ORDER BY audio_id,a"):
        flat.setdefault(aid, []).append((round(a, 2), round(b, 2), src or "", zh or ""))
    clips = {}
    for g, p, n in sub.execute("SELECT group_id,position,n FROM npc_group_clip"):
        clips[(g, p)] = n2id.get(n)
    ginfo = {r[0]: r for r in sub.execute(
        "SELECT id,category,kind,title,duration FROM npc_group")}
    bysec = {}
    for g, p, cn, role, a, b, zh in sub.execute(
            "SELECT group_id,position,cue_number,role,a,b,zh FROM npc_group_cue "
            "ORDER BY group_id,position,cue_number"):
        lst = flat.get(clips.get((g, p)) or "", [])
        src = lst[cn - 1][2] if cn - 1 < len(lst) else ""
        bysec.setdefault(g, []).append([round(a, 2), round(b, 2), src, zh or "", role or ""])
    secs, groups, gidx = [], [], {}
    for g, rows in bysec.items():
        info = ginfo.get(g)
        if not info:
            continue
        cat = info[1] if info[1] in NPC_CATS else NPC_CATS[0]
        kind = KIND_NPC.get(info[2], info[2])
        if kind not in gidx:
            gidx[kind] = len(groups)
            groups.append({"name": kind, "cat": cat})
        secs.append([gidx[kind], NPC_CATS.index(cat), pretty(info[3] or g), g, round(info[4] or 0, 1), rows])
    secs.sort(key=lambda s: (s[1], s[2], s[3]))
    return dict(cats=NPC_CATS, groups=groups, sections=secs,
                edition=meta.get("subtitle_revision", ""),
                source="GameSub NPC 对话库 · npc/subtitles.zh-Hans.sqlite")


# ---------------------------------------------------------------- build
def build(tag, data, csv_name, csv_head, csv_row):
    groups, secs = data["groups"], data["sections"]
    gidx = {g["name"]: i for i, g in enumerate(groups)}
    payload_sections, payload_cues = [], []
    total_cues = total_sec = 0
    en_chars = zh_chars = en_words = 0
    for sec in secs:
        gi, ci, title, sub, dur, rows = sec[:6]
        si = len(payload_sections)
        payload_sections.append([gi, ci, title, sub, dur, len(rows)])
        for r in rows:
            payload_cues.append([si] + r)
            en_chars += len(r[2])
            zh_chars += len(r[3])
            en_words += len(r[2].split())
        total_cues += len(rows)
        total_sec += dur
    payload = {
        "meta": {"tag": tag, "cats": data["cats"], "groups": len(groups),
                 "sections": len(payload_sections), "cues": total_cues,
                 "en_chars": en_chars, "zh_chars": zh_chars, "en_words": en_words,
                 "dur": round(total_sec, 1), "edition": data["edition"],
                 "source": data["source"]},
        "groups": groups, "sections": payload_sections, "cues": payload_cues,
    }
    p = OUT / ("data_%s.js" % tag)
    p.write_text("window.DATA=" + json.dumps(payload, ensure_ascii=False,
                                             separators=(",", ":")).replace("</", "<\\/") + ";",
                 encoding="utf-8")

    with (OUT / csv_name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(csv_head)
        i = 0
        for sec in secs:
            gi, ci, title, sub, dur, rows = sec[:6]
            gname = groups[gi]["name"]
            for r in rows:
                i += 1
                w.writerow(csv_row(i, gname, data["cats"][ci], title, sub, r, sec))
    print(f"{tag:<7} sections={len(payload_sections):>6} cues={total_cues:>6} "
          f"json={p.stat().st_size/1048576:.2f}MB csv={(OUT/csv_name).stat().st_size/1048576:.2f}MB")


def hms(s):
    m, x = divmod(max(0.0, float(s)), 60)
    return f"{int(m):02d}:{x:05.2f}"


def main():
    radio = load_radio()
    build("radio", radio, "GTA6-1-电台播客-中英对照.csv",
          ["序号", "分类", "电台", "段落", "音轨ID", "起始", "结束", "英文原文", "中文译文"],
          lambda i, g, c, t, s, r, sec: [i, c, g, s, sec[6] if len(sec) > 6 else "", hms(r[0]), hms(r[1]), r[2], r[3]])

    lyr = load_lyrics()
    build("lyrics", lyr, "GTA6-2-歌词-中英对照.csv",
          ["序号", "艺人", "歌曲", "起始", "结束", "英文原文", "中文译文"],
          lambda i, g, c, t, s, r, sec: [i, g, t, hms(r[0]), hms(r[1]), r[2], r[3]])

    npc = load_npc()
    build("npc", npc, "GTA6-3-NPC对话-中英对照.csv",
          ["序号", "分类", "场景类型", "场景素材", "场景ID", "角色", "起始", "结束", "英文原文", "中文译文"],
          lambda i, g, c, t, s, r, sec: [i, c, g, t, s, r[4], hms(r[0]), hms(r[1]), r[2], r[3]])


if __name__ == "__main__":
    main()
