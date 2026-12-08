# GTA VI 游戏文本 · 中英对照

从 [Veyra](https://github.com/Likely7/Veyra-NRVideo) 的 GameSub 字幕库里提取游戏内文本，生成**可离线搜索的中英对照页面**。

四类内容共 **1,249,341 句**：电台与播客、歌曲歌词、街头 NPC 对话、警用无线电台词。仓库里只有脚本，数据在你本机生成。

> 本项目只做「提取 + 排版」，不含任何音频或游戏文件。游戏文本版权归 Rockstar Games / Take-Two，详见 [NOTICE.md](NOTICE.md)。

---

## 内容概览

| 分类 | 句数 | 段落 | 时长 | 页面形式 |
|---|---:|---:|---:|---|
| 电台 / 播客 | 33,728 | 5,109 段音频 | 33.8 h | 单页，37 个分组 |
| 歌曲歌词 | 32,172 | 798 首 | 51.8 h | 单页，728 位艺人 |
| NPC 对话 | 98,715 | 14,629 个场景 | 81.6 h | 单页，带 A/B 角色 |
| 警频 | 1,084,726 | 28 卷 49 册 | — | 目录 + 分册 |
| **合计** | **1,249,341** | — | — | — |

每条都是「英文原话 + 简体中文译文 + 时间码」，原文与译文均为上游社区听录 / 翻译。

---

## 快速开始

```bash
git clone https://github.com/caikunxy123-afk/gta6-bilingual-subs.git
cd gta6-bilingual-subs

# 1) 从官方分卷包里定点提取 9 个库文件（约 69 MB，CRC 校验）
python scripts/fetch_assets.py

# 2) 解压警频库（需要 zstd 命令行）
zstd -d -f data/official/GameSub/.distribution/police/unified.subtitles.zh-Hans.sqlite.zst \
     -o data/official/GameSub/.distribution/police/unified.subtitles.zh-Hans.sqlite

# 3) 导出数据（data_*.js + 3 个 CSV）
python scripts/export_all.py

# 4) 生成三个单页
python scripts/build_pages.py

# 5) 生成警频分册站点
python scripts/build_police.py
```

**前置条件**：Python 3.10+、`zstd` 命令行、能访问 GitHub Releases、约 1.2 GB 磁盘（库文件 900 MB + 产物 210 MB）。脚本只用标准库，无需 `pip install`。

### 产物结构

```
out/
├─ GTA6-1-电台播客-中英对照.html      4.0 MB   单文件，双击即开
├─ GTA6-2-歌词-中英对照.html          3.0 MB
├─ GTA6-3-NPC对话-中英对照.html      12.0 MB
├─ GTA6-1/2/3-*.csv                   28 MB    Excel 直接打开（UTF-8 BOM）
├─ data_radio/lyrics/npc.js                  网页数据包，可二次开发
└─ police/
   ├─ index.html                              字母索引目录
   └─ a-1.html … w-8.html              49 册   每册 4 万句
```

---

## 页面能做什么

- **中英实时搜索**，命中处高亮，英文和中文都参与匹配
- **筛选**：按分类（播客 / DJ 串词 / 新闻 / 广告 / 台标）、按电台或节目、按艺人、按 NPC 场景类型、按警频频道
- **三种显示模式**：双语 / 中文优先 / 仅原文（纯 CSS 切换，不重渲染）
- **点句复制**，每段右上角「复制整段」导出整段对话
- **滚动懒加载**：NPC 页近 10 万句、警频每册 4 万句，只渲染可视区域
- 四个页面顶部互相跳转

### 警频为什么是分册

全量 108 万句文本约 140 MB，单页装不下；而且 1,084,726 行刚好超过 Excel 单表上限（1,048,576 行）。按英文首字母分 28 卷、每卷按 4 万句切册，单册 3–6 MB，符合查词习惯。

由于体量原因，**警频搜索只在当前册内生效**，跨册请用顶部字母索引跳转。

---

## 实现要点

### 1. 不下 3 GB，只取 69 MB

上游把四套库塞在 2.94 GiB 的双分卷包里，但每个文件都是独立 zip 条目：

1. `HEAD` 取两个分卷长度
2. `Range` 读 `.002` 尾部 EOCD，拿到中央目录偏移与大小
3. 解析 3,781 个条目；`radio/` 下的条目用 **ZIP64 扩展字段**（`0xFFFFFFFF` 占位），需从 extra field 取 64 位真实偏移
4. 按 local header 偏移定点 `Range` 拉取，raw-deflate 解压
5. 逐条比对 **CRC32** 与解压长度

`fetch_assets.py` 里固定了目标文件清单与官方 SHA256，可重复运行。

### 2. NPC 的三步对齐

NPC 的中文和英文存在两张表里，中间隔了两层：

```
npc_group_clip(group_id, position, n)  →  fingerprints.tracks.n  →  audio_id
npc_group_cue(group_id, position, cue_number, role, zh)   ← 只有中文
subtitle_cue(audio_id, a, b, src, zh)                     ← 英文在这
```

按 `(audio_id, 第 cue_number 句)` 把英文接回中文。抽查场景中英句序 6/6 一致；全库 98,715 句里仅 376 句（0.38%）因原音轨句数不足对不齐。

### 3. 警频去重与分卷

原始 1,112,704 条 → 按 `(src, zh)` 去重到 1,084,726 条。按英文首字母归卷（W 28.2 万、T 18.2 万、S 17.3 万……），每卷按 4 万句切册。

---

## 数据来源

| 项 | 值 |
|---|---|
| 播放器 | [`Likely7/Veyra-NRVideo`](https://github.com/Likely7/Veyra-NRVideo) Release `v2.2.5`「电台字幕完整四库版」 |
| 数据 Release | [`liusihang/Veyra-LocalizationPlus`](https://github.com/liusihang/Veyra-LocalizationPlus) `localizationplus-db-2026.12.7` |
| 电台库版本 | `2026-12-07-snapmatic-mix-v1` |
| 歌词库版本 | `2026-12-05-csv-polish-v2` |
| NPC 库版本 | `2026-12-05-street-dogwalker-v5` |
| 警频库版本 | `d7807a1d…`（SHA256 见 [docs/SOURCES.md](docs/SOURCES.md)） |

库结构、字段含义、去重规则见 [docs/DATA.md](docs/DATA.md)；版本常量与校验值见 [docs/SOURCES.md](docs/SOURCES.md)。

---

## 已知限制

- 译文是口语化意译，脏话、俚语、方言都有对应处理，但**不是逐词直译**。
- NPC 原文标注 `subtitle_human_listening_reviewed = false`，存在错听（如 `it s` 缺撇号）。
- 同一段 NPC 台词可能出现在多个场景，按场景展开时会重复出现（上游场景复用，不是重复导出）。
- 警频每条都是独立音轨，起始时间恒为 0，页面只显示时长。
- 上游数据更新后脚本可能失效，改 `fetch_assets.py` 里的版本常量即可。

---

## 免责声明

- 本项目**非官方**，与 Rockstar Games、Take-Two Interactive 无关联。
- 游戏文本版权归权利方所有；本项目只提供提取工具，不主张任何文本权利。
- 仅供个人学习、语言研究与无障碍辅助使用，**请勿商用或再分发游戏原文**。
- 详细的权利归属与使用限制见 [NOTICE.md](NOTICE.md)。

---

## English

A small toolkit that extracts in-game text (radio, lyrics, NPC dialogue, police radio) from the publicly distributed Veyra / GameSub subtitle databases and renders offline, searchable bilingual (EN → zh-Hans) HTML pages.

This repository contains **scripts and documentation only** — no game text, audio, or databases. Data is fetched and generated locally by the user.

Requirements: Python 3.10+, `zstd` CLI, ~1.2 GB disk. Standard library only.

All game text is © Rockstar Games / Take-Two Interactive. Provided for personal study and accessibility use only; not affiliated with or endorsed by the rights holders.

---

## License

代码与文档：[MIT](LICENSE)。游戏文本不在许可范围内，见 [NOTICE.md](NOTICE.md)。
