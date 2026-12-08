# NOTICE

## 1. 本仓库是什么

本仓库只包含**工具链**：从第三方公开发布的字幕数据库里提取文本、生成检索页面的 Python 脚本，以及相关说明文档。

**本仓库不包含任何游戏文本、音频或字幕数据库。** 所有数据由使用者在本机运行脚本生成，不随仓库分发。

## 2. 数据来源

脚本从以下公开项目下载数据（均为第三方社区项目，非本项目所有）：

| 项目 | 用途 |
|---|---|
| [`Likely7/Veyra-NRVideo`](https://github.com/Likely7/Veyra-NRVideo) | Veyra 播放器，其 Release `v2.2.5` 的「电台字幕完整四库版」分卷包内含四套 GameSub 字幕库 |
| [`liusihang/Veyra-LocalizationPlus`](https://github.com/liusihang/Veyra-LocalizationPlus) | GameSub 字幕引擎的本地化分支，另有数据 Release `localizationplus-db-2026.12.7` |
| [`liusihang/GTAVI-Radio-ZH`](https://github.com/liusihang/GTAVI-Radio-ZH) | 电台 / 播客中文字幕库的早期公开版本 |

这些库中的英文原文为社区听录，中文译文为社区翻译，均由上游项目制作。

## 3. 权利归属

- **游戏文本**（对白、歌词、电台与警频台词）版权归 **Rockstar Games / Take-Two Interactive** 所有。本项目不对其主张任何权利。
- **Veyra / GameSub 引擎代码**采用 **GPL-3.0**（含第 7 条 SDK 链接附加许可），本项目仅调用其公开分发的数据文件，未修改、未再分发其代码。
- **上游的字幕整理与翻译成果**归各上游项目作者所有。
- **本仓库的脚本与文档**采用 MIT 许可，见 `LICENSE`。

## 4. 使用限制

本项目面向**个人学习、语言研究与无障碍辅助**用途。请勿：

- 将提取出的文本用于商业用途；
- 大规模再分发游戏原文；
- 用于训练模型或构建商业数据集。

若权利方提出异议，请停止使用并删除本地生成的数据。

## 5. 免责

- 字幕为社区听录，存在错听、漏句、时间轴偏差，不保证准确。
- 上游数据结构可能随版本更新变化，脚本可能失效。
- 使用本工具产生的一切后果由使用者自行承担。

## 6. 商标

GTA、Grand Theft Auto、Vice City 及相关名称、标识为 Rockstar Games 的商标或注册商标。本项目与 Rockstar Games、Take-Two Interactive 无任何关联，未获其授权或认可。
