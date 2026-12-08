# 数据结构与字段说明

本文说明四套字幕库的表结构、字段含义，以及本项目做的分类 / 去重 / 对齐规则。

---

## 一、公共字幕表

四套库都用同一张表存逐句字幕：

```sql
subtitle_cue(
  audio_id TEXT,   -- 音轨 ID，形如 audio_1d154d000_00000000_18c39e4a
  a        REAL,   -- 该句在音轨内的起始秒
  b        REAL,   -- 结束秒
  src      TEXT,   -- 英文原话（社区听录）
  zh       TEXT,   -- 简体中文译文
  speaker  TEXT    -- 说话人 / 频道，多数库为空
)
```

时间码是**音轨内的相对时间**，不是游戏内绝对时间。

---

## 二、电台 / 播客 `radio/`

| 文件 | 内容 |
|---|---|
| `tracks.sqlite` | `tracks(n, id, title, duration, info)`，5,109 条 |
| `subtitles.zh-Hans.sqlite` | `subtitle_cue`，33,728 条 |

`tracks.id` 与 `subtitle_cue.audio_id` 直接对应。

### 标题格式与分类

标题有两种形态，第二段是引擎内部的片段类型：

```
Honey FM · dj_banter · 1629b2c7        ← 电台名 · 类型 · 哈希
Drunk Kings · Episode #403 - The Real Dimez   ← 播客：节目 · 单集
广告 001 · Weazel News.                 ← 广告 / 新闻：编号 · 备注
```

本项目按以下规则归入 5 个分类：

| 分类 | 判定 | 类型标签（部分） |
|---|---|---|
| 播客 | 标题不含三段式，或第二段是单集/原段 | 第 N 集 · 原段 M |
| DJ串词 | 其余三段式 | DJ 闲聊、口播、播音、栏目段落、歌曲串词 |
| 新闻 | 标题以「新闻」开头 | 新闻 001 |
| 广告 | 标题以「广告」开头 | 电台广告 |
| 台标过场 | 类型属于 ident / intro / outro / showintro / showoutro 系列 | 台标、开场、收尾、节目开场 |

`dj_banter`、`talk`、`speech`、`segment` 等归入 DJ 串词；以歌名作类型的条目（如 `lemonade`）也归入 DJ 串词，标签写作「歌曲串词 · Lemonade」。

---

## 三、歌词 `music/`

| 文件 | 内容 |
|---|---|
| `tracks.sqlite` | `tracks(n, id, title, duration, info)`，798 条 |
| `subtitles.zh-Hans.sqlite` | `subtitle_cue`，32,172 条 |

`tracks.info` 是 JSON，关键字段：

```json
{
  "title": "Talk Talk",
  "artist": "TALK TALK",
  "display_title": "Talk Talk",
  "instrumental": false,
  "has_final_subtitle": true,
  "source_audio_kind": "game_original_full_mix",
  "full_length": true
}
```

- `instrumental = true` 的 43 首标为「纯音乐」，只有器乐/人声标注，无逐句歌词。
- 页面标题显示为 `歌名 — 艺人`，按艺人排序，可按艺人筛选。

---

## 四、NPC 对话 `npc/`

NPC 是四套库里唯一有**场景结构**的，用 5 张表描述：

| 表 | 行数 | 作用 |
|---|---:|---|
| `npc_group` | 14,671 | 场景：`id, category, kind, title, duration, arrangement` |
| `npc_group_clip` | 43,562 | 场景内的音频片段：`group_id, position, n, role, voice, part, take, a, b` |
| `npc_group_cue` | 98,715 | 场景内逐句中文：`group_id, position, cue_number, role, a, b, zh, note` |
| `npc_cue_origin` | 82,134 | 平铺字幕到场景的反查：`n, cue_number, group_id, position, role` |
| `subtitle_cue` | 82,134 | 逐句中英字幕 |

另有 `fingerprints.sqlite` 的 `tracks(n, id, title, duration)`，负责把内部序号 `n` 映射到 `audio_id`。

### 对齐流程

`npc_group_cue` 只有中文，英文要绕两步取回：

```
npc_group_clip(group_id, position, n)
        └─ fingerprints.tracks(n).id  →  audio_id
                └─ subtitle_cue[audio_id] 按 a 排序，第 cue_number 句即对应英文
```

验证方式：取同一 `(group_id, position)`，比较 `npc_group_cue` 与 `subtitle_cue` 的中文序列。抽查多个场景句序完全一致；全库 98,715 句里 376 句（0.38%）因原音轨句数不足取不到英文，输出空串。

### 场景分类

| category | kind | 场景数 | 说明 |
|---|---|---:|---|
| 短句往返 | short_pairing_example | 8,209 | 两句一组的短对话 |
| 双向及群体场景分段 | structured_pairing_example | 974 | 多角色完整对话 |
| 未配对及场景发言素材 | unpaired_variant_pack | 3,488 | 单句素材，无配对 |
| 单方长篇 | monologue_asset_group / phone_event_sequence / explicit_solo_parts | 1,295 | 独白、电话 |
| 遛狗 | independent_clip | 382 | 遛狗时对狗说话 |
| 街头成对步行 | independent_clip | 281 | 走路时闲聊 |

### 角色

`role` 有 3 个值：`A`（84,307 句）、`B`（13,728 句）、`INITIATOR`（680 句）。页面上以徽章显示。

---

## 五、警频 `police/`

| 文件 | 内容 |
|---|---|
| `.distribution/police/unified.subtitles.zh-Hans.sqlite.zst` | zstd 压缩的 SQLite，解压后 351 MB |
| `subtitle_cue` | 1,112,704 条 |
| `subtitle_sources` | 1,112,690 条，`canonical_source_id, source_asset_id, selection, available_cue_sets` |

### 去重

同一句台词会因不同音轨重复入库。按 `(src, zh)` 去重，保留首次出现的 `speaker` 与时长：

```
1,112,704 → 1,084,726（去掉 27,978 条重复）
```

### 说话人

只有 4 个值，页面按徽章区分：

| speaker | 页面标签 | 条数 |
|---|---|---:|
| `Central/heli dispatch` | 调度中心 | 1,046,898 |
| （空） | 无标注 | 37,356 |
| `空中警用扩音` | 空中扩音 | 321 |
| `机场塔台` | 机场塔台 | 151 |

### 分卷规则

按 `src` 首字符归卷：字母 → A–Z 卷，数字 → `0–9` 卷，其余 ASCII → `符号` 卷，非 ASCII → `中文` 卷。卷内按 `src.lower()` 排序，每 40,000 句切一册。

警频每条都是独立音轨，`a` 恒为 0，`b` 即该句时长，所以页面显示时长而非起点。

---

## 六、输出格式

### `data_*.js`

页面数据以 `window.DATA = {...}` 形式内嵌：

```js
{
  meta:     { tag, cats, groups, sections, cues, en_chars, zh_chars, en_words, dur, edition, source },
  groups:   [ { name, cat } ],                        // 筛选下拉用
  sections: [ [groupIdx, catIdx, title, sub, dur, nCues] ],
  cues:     [ [sectionIdx, a, b, src, zh, role?] ]    // role 仅 NPC 有
}
```

用数组而非对象，是为了把 12 MB 的 NPC 数据压到可接受体积。

### CSV

| 文件 | 列 |
|---|---|
| `GTA6-1-电台播客` | 序号, 分类, 电台, 段落, 音轨ID, 起始, 结束, 英文原文, 中文译文 |
| `GTA6-2-歌词` | 序号, 艺人, 歌曲, 起始, 结束, 英文原文, 中文译文 |
| `GTA6-3-NPC对话` | 序号, 分类, 场景类型, 场景素材, 场景ID, 角色, 起始, 结束, 英文原文, 中文译文 |

均为 UTF-8 with BOM，Excel 双击不乱码。警频未生成 CSV（108 万行超出 Excel 单表上限）。
