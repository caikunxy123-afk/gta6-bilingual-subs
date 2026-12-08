# -*- coding: utf-8 -*-
"""把三套数据分别注入页面模板，生成三个独立 HTML。"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(description="把 data_*.js 注入模板，生成三个单页 HTML")
ap.add_argument("--out", default=str(ROOT / "out"), help="输出目录（需与 export_all.py 一致）")
OUT = Path(ap.parse_args().out)
TPL = (ROOT / "scripts" / "page.html").read_text(encoding="utf-8")

PAGES = {
    "radio": dict(
        file="GTA6-1-电台播客-中英对照.html",
        title="GTA VI 电台与播客 · 中英对照",
        kicker="GTA VI · 游戏内电台 / 播客 / 新闻 / 广告",
        h1="电台与播客台词全集",
        sub="18+ 家电台的 DJ 串词、13 档播客、Weazel News 新闻、电台广告与台标过场，逐句中英对照",
        ph="搜索中英文台词，如「罪恶城」「Vice City」「sponsor」",
        select_all="全部电台 / 节目",
        about="""<b>关于这份数据</b><br>
    取自官方 <code>Likely7/Veyra-NRVideo</code> Release <code>v2.2.5</code> 的「电台字幕完整四库版」分卷包（<code>GameSub/radio</code>），
    用 HTTP Range 定点提取 <code>tracks.sqlite</code> 与 <code>subtitles.zh-Hans.sqlite</code>，CRC 校验通过。
    每条为英文原话 + 简体中文译文 + 时间码。<br>
    <div class="row">
      <div><b>已收录</b><br>DJ 串词与歌曲介绍、播客全 20 集、新闻播报、广告、台标过场。</div>
      <div><b>同一套数据</b><br>歌词见「歌词」页，NPC 街头对话见「NPC 对话」页，三页同源同版本。</div>
      <div><b>使用提示</b><br>点任意一行复制该句；每段右上角「复制」导出整段。<code>/</code> 聚焦搜索，<code>Esc</code> 清空。</div>
    </div>""",
    ),
    "lyrics": dict(
        file="GTA6-2-歌词-中英对照.html",
        title="GTA VI 歌曲歌词 · 中英对照",
        kicker="GTA VI · 游戏内歌曲 / 电台曲目",
        h1="歌词中英对照",
        sub="798 首游戏内曲目，逐句英文原词与中文译文，按艺人排序；含 43 段纯音乐标注",
        ph="搜索歌词或歌名，如「talk」「midnight」「Kodak」",
        select_all="全部艺人",
        about="""<b>关于这份数据</b><br>
    取自官方 <code>v2.2.5</code> 四库版包内 <code>GameSub/music</code>（<code>tracks.sqlite</code> + <code>subtitles.zh-Hans.sqlite</code>），
    版本 <code>2026-12-05-csv-polish-v2</code>，CRC 校验通过。每首歌按时间码逐句给出英文原词与中文译文。<br>
    <div class="row">
      <div><b>已收录</b><br>798 段完整曲目（含 43 段纯音乐），覆盖各电台音乐频道与剧情插曲。</div>
      <div><b>说明</b><br>纯音乐条目仅有人声/器乐标注，无逐句歌词；译文为意译，保留押韵感的处理。</div>
      <div><b>使用提示</b><br>左侧下拉可按艺人筛选；点句复制，段右上角可整首导出。</div>
    </div>""",
    ),
    "npc": dict(
        file="GTA6-3-NPC对话-中英对照.html",
        title="GTA VI NPC 对话 · 中英对照",
        kicker="GTA VI · 街头 NPC 与场景对话",
        h1="NPC 对话中英对照",
        sub="14,629 个对话场景 / 98,715 句台词，按场景分类整理，标注说话角色（A / B / INITIATOR）",
        ph="搜索台词，如「警察」「suspect」「星星」",
        select_all="全部场景类型",
        about="""<b>关于这份数据</b><br>
    取自官方 <code>v2.2.5</code> 四库版包内 <code>GameSub/npc</code>（<code>fingerprints.sqlite</code> + <code>subtitles.zh-Hans.sqlite</code>），
    版本 <code>2026-12-05-street-dogwalker-v5</code>，CRC 校验通过。场景、角色、句序来自 <code>npc_group</code> /
    <code>npc_group_clip</code> / <code>npc_group_cue</code> 三张表，英文原文按 <code>cue_number</code> 与音频逐句对齐。<br>
    <div class="row">
      <div><b>场景分类</b><br>短句往返、双向及群体场景分段、未配对素材、单人独白、遛狗、街头成对步行。</div>
      <div><b>角色标注</b><br>A / B 为对话双方，INITIATOR 为发起方；同一段台词可能在不同场景中重复出现。</div>
      <div><b>数据性质</b><br>原文为社区听录（Qwen 词级时间戳 + 人工/模型校对），个别句子存在错听，仅供参考。</div>
    </div>""",
    ),
}

for tag, cfg in PAGES.items():
    data = (OUT / ("data_%s.js" % tag)).read_text(encoding="utf-8")
    html = (TPL
            .replace("__TITLE__", cfg["title"])
            .replace("__KICKER__", cfg["kicker"])
            .replace("__H1__", cfg["h1"])
            .replace("__SUB__", cfg["sub"])
            .replace("__PH__", cfg["ph"])
            .replace("__ABOUT__", cfg["about"])
            .replace("__DATA__", data))
    html = html.replace('<script>window.DATA=',
        '<script>window.PAGE={selectAll:"%s"};</script>\n<script>window.DATA=' % cfg["select_all"])
    dst = OUT / cfg["file"]
    dst.write_text(html, encoding="utf-8")
    print(f"{cfg['file']:<40} {dst.stat().st_size/1048576:>6.2f} MB")
