# 数据来源与校验

记录本项目依赖的上游版本、提取清单和校验方式。上游更新后，按文末步骤改常量即可。

---

## 一、版本常量在哪里

| 常量 | 文件 | 当前值 |
|---|---|---|
| 上游 Release | `scripts/fetch_assets.py` → `BASE` | `v2.2.5` |
| 分卷文件名 | `scripts/fetch_assets.py` → `PARTS_NVIDIA` / `PARTS_AMD` | `...-win64-portable-RadioSub.zip.001/.002` |
| 目标文件清单 | `scripts/fetch_assets.py` → `WANT` | 9 项，见下 |

---

## 二、提取清单

从 `Veyra-2.2.5-NVIDIA-win64-portable-RadioSub.zip.001 + .002`（合计 2.94 GiB）中定点提取：

| 路径 | 大小 | 用途 |
|---|---:|---|
| `GameSub/radio/tracks.sqlite` | 7.2 MB | 电台音轨元数据 |
| `GameSub/radio/subtitles.zh-Hans.sqlite` | 6.4 MB | 电台字幕 33,728 条 |
| `GameSub/music/tracks.sqlite` | 2.8 MB | 歌曲元数据 798 条 |
| `GameSub/music/subtitles.zh-Hans.sqlite` | 4.4 MB | 歌词 32,172 条 |
| `GameSub/npc/fingerprints.sqlite` | 50.9 MB | NPC 序号 → audio_id 映射 |
| `GameSub/npc/subtitles.zh-Hans.sqlite` | 38.6 MB | NPC 场景与字幕 82,134 条 |
| `GameSub/npc/conversations.json` | 5.0 MB | NPC 场景目录（本项目未使用） |
| `GameSub/.distribution/police/unified.subtitles.zh-Hans.sqlite.zst` | 48.7 MB | 警频字幕 1,112,704 条（zstd） |
| `GameSub/.distribution/resources.json` | 2.2 KB | 资源清单与版本号 |

合计约 **69 MB**（解压后约 900 MB）。

---

## 三、校验方式

### 1. CRC32（自动）

`fetch_assets.py` 解析 zip 中央目录时，会拿到每个条目的 `CRC-32` 与 `uncompressed size`，解压后逐条比对：

```
OK  GameSub/npc/subtitles.zh-Hans.sqlite   38.6 MB  crc=match
```

任何一项不匹配会打印 `BAD` / `MISMATCH`，可据此判断上游是否换了包。

### 2. 官方 SHA256（可选）

上游在同一个 Release 里提供 `SHA256SUMS.txt`，覆盖两个分卷与合并后的 ZIP。若想校验整包：

```bash
curl -LO https://github.com/Likely7/Veyra-NRVideo/releases/download/v2.2.5/SHA256SUMS.txt
sha256sum Veyra-2.2.5-NVIDIA-win64-portable-RadioSub.zip.00*
```

本项目只取部分字节，因此**不校验分卷整体哈希**，改用条目级 CRC32——精度等价，代价小得多。

### 3. 电台库的固定哈希

`scripts/gamesub/stage_runtime.py`（上游源码）中写死了早期电台库的 SHA256，可用于交叉核对：

| 文件 | SHA256 |
|---|---|
| `Radio_library_CHS.zip`（`2026-12-03-r3`） | `9c6ea4fea8fc10370198754bbae51ec077f444fff3063096e4ddf8ffbcb599c0` |
| `Radio_library_CHT.zip`（同上） | `7cf9a827e6393bb2e246a73b1b1592b8e3a6b962ffdaa92d939dab4ef023145d` |

注意：本项目用的是 `v2.2.5` 包内的 `radio/subtitles.zh-Hans.sqlite`（版本 `2026-12-07-snapmatic-mix-v1`），比上面这两个 `r3` 库更新，所以哈希不同是正常的。

---

## 四、上游版本号对照

| 库 | 版本字段 | 值 |
|---|---|---|
| 电台 | `subtitle_revision` | `2026-12-07-snapmatic-mix-v1` |
| 歌词 | `subtitle_revision` | `2026-12-05-csv-polish-v2` |
| NPC | `subtitle_revision` | `2026-12-05-street-dogwalker-v5` |
| 警频 | `subtitle_revision` | `d7807a1dd847d79f0cda77a3e7fc6a9d36ced5800a2d237530f746f126e9885c` |

页面页脚会显示对应版本号，可用于判断数据新旧。

---

## 五、上游更新后怎么改

1. 去 [Veyra Releases](https://github.com/Likely7/Veyra-NRVideo/releases) 找到新的「电台字幕完整四库版」；
2. 改 `scripts/fetch_assets.py` 的 `BASE` 与 `PARTS_*` 文件名；
3. 若条目路径变了，同步改 `WANT` 列表；
4. 重跑 `python scripts/fetch_assets.py`，看是否全部 `crc=match`；
5. 若某库表结构有变，`export_all.py` / `build_police.py` 里的查询需要跟着调整。

另一种更轻的来源：`liusihang/Veyra-LocalizationPlus` 的数据 Release `localizationplus-db-2026.12.7`，四库分开发布（Radio 34.6 MB / Music 48.3 MB / NPC 79.3 MB / Police 1,910.8 MB）。本项目没用它，因为分卷包里的单文件更小、更适合 Range 定点提取。
