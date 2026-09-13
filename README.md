# 无人深空存档编辑器 · 简体中文版

[No Man's Sky Save Editor](https://github.com/goatfungus/NMSSaveEditor)（作者 GoatFungus）的简体中文汉化版。

在原版基础上做了**全面汉化**和**界面美化**，并打包成**单文件 exe**——内置 Java 运行时，**用户不需要安装 Java**，双击即用。

> 基于原版 **1.21.0 (SWARM)** 制作。

---

## 截图

浅色主题：

![](screenshots/light.png)

深色主题：

![](screenshots/dark.png)

---

## 下载与使用

1. 到 [Releases](../../releases) 页面下载 `NMSSaveEditor-CN.exe`
2. 双击运行

首次启动会解压运行时到 `%LOCALAPPDATA%\NMSSaveEditor-CN`（约 7 秒），之后启动只需 1～2 秒。

**无需安装 Java，无需解压，单个文件。**

---

## 汉化范围

界面文本、物品库、游戏数据全部中文化：

| 内容 | 覆盖 |
|---|---|
| 界面标签、按钮、对话框 | 全部 |
| 枚举下拉框（19 个） | 全部 |
| 物品名称 | 4480 / 4807 |
| 物品副标题 | 4506 / 4735 |
| 物品描述 | 4489 / 4490 |
| 赛季 / Twitch / 平台奖励 | 686 / 686 |
| 已知单词（外星语） | 2150 / 2150 |
| 护卫舰 | 178 / 178 |
| 殖民地 | 180 / 180 |

术语尽量贴合**官方中文译名**——汉化时直接调用了游戏自身的本地化数据（从游戏文件中提取的英中对照表），而非机翻。

少数未译项属于**本就不该翻译**的内容：

- `SSV Normandy SR1` 等专有名词
- 外星语拟声词（`aiee`、`zzzzz`）
- 游戏运行时模板（`%FUN_ADJ% %FACILITY%`）——原版和官方中文都是这个形式
- 存档字段名（`Technology`、`Weapon` 等）——它们是存档标识符，翻译会**损坏存档**

---

## 界面主题

内置两套主题，可在 **文件 → 设置 → 界面主题** 中切换（原版提供的 Light / Dark / IntelliJ / Darcula 等选项都能用）：

- **浅色**：冷调仪表面板 `#F1F4F9` + 琥珀橙强调色 `#E8622A`
- **深色**：深空舱内 `#0D1117` + 亮琥珀 `#FF7A3C`

配色取意《无人深空》UI 的橙色识别色。字体使用 **HarmonyOS Sans SC**（系统没有时自动回退）。

---

## 系统要求

- Windows 10 / 11（64 位）
- **不需要**安装 Java

---

## 已知问题

- 少数物品名未汉化（约 7%），多为程序化生成名称或官方本地化数据中缺失的条目
- 汉化基于原版 1.21.0。**游戏或修改器更新后需重新汉化**（见下）

---

## 汉化工具链

`tools/` 目录包含完整的汉化工具，**可以在原版更新后重新跑一遍**。

原作者的 jar 是**混淆过的字节码，没有公开源码**，所以汉化是在 class 文件层面完成的：

```
tools/
├── jclass.py            Java class 常量池读写（支持变长替换）
├── cmod.py              向 class 追加方法（用于枚举 toString 注入）
├── patch_jar.py         纯内存改写 zip（避开 Windows 大小写不敏感导致的类名冲突）
├── uisite.py            用 javap 定位「界面调用」指令，区分界面文本与数据
├── build_cn.py          界面汉化 + 打包
├── build_db_cn.py       游戏数据表汉化（items/words/rewards/frigates/settlements）
├── build_enum_cn.py     枚举显示名汉化（注入 toString）
├── verify_enums.py      校验：枚举常量名未被误改（防止损坏存档）
├── inventory.py         全量扫描未汉化的界面文本
├── theme_final.properties   主题配置
├── CNEnum.java          枚举显示名映射表
└── Launcher.cs          自解压启动器（单文件 exe）
```

### 关键设计：为什么改 `toString()` 而不是改字符串

程序里那些下拉框的值（`Lush`、`Predator`、`Hauler`……）**同时是存档里的标识符**。直接翻译会让存档读不出、写不对。

反编译确认程序把两条路径分开了：

| 用途 | 走的路径 |
|---|---|
| 界面显示 | `cP` → `DefaultListCellRenderer` → **`Enum.toString()`** |
| 存档读写 | `cO.c()` → **`Enum.name()`** |

所以只覆写 `toString()`、保留 `name()` 英文——显示是中文，存档照旧。

`tools/exclude.json` 记录了**禁止翻译的存档标识符**，`verify_enums.py` 会在每次构建后校验。

### 重新汉化的流程

```bash
# 1. 从游戏安装目录提取官方本地化数据，生成 official_en.json / official_cn.json
# 2. 构建
python build_cn.py  full_cn.jar
python build_db_cn.py NMSSaveEditor-CN.jar full_cn.jar
python build_enum_cn.py
# 3. 打包（先生成 jlink 运行时，见 tools/make_payload.py 头部注释）
python make_payload.py NMSSaveEditor-CN.jar rt
python build_exe.py
```

---

## 致谢

- 原程序作者 **[GoatFungus](https://github.com/goatfungus)** —— 本工具完全基于他的作品
- 原项目：https://github.com/goatfungus/NMSSaveEditor
- 作者声明该工具**永远免费**，如果对你有帮助，可以去他的 [Patreon](https://www.patreon.com/goatfungus) 支持一下

## 免责声明

- 本项目是**非官方**粉丝汉化，与 Hello Games 及原程序作者无关
- 《无人深空》游戏文本与数据的版权归 **Hello Games** 所有
- 修改存档有风险，**请自行备份**。原程序自带自动备份功能
- 本汉化版**不提供自动更新**（原版的 `-autoupdate` 会下载英文原版覆盖汉化）
