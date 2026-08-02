# DB-5035 Qing Compressor — CLAP 迁移 Archive（转交文档）

> 文档性质:项目封存 + 转交档案。完整记录 CLAP 格式迁移的探索路径、根因分析、已解决问题、未解决问题。
> 最后更新:2026-08-01 | 作者:李龙一 (Lennardxx0UnS) + Hermes Agent

---

## 0. 给接手人的 30 秒摘要

- **目标**:让 DB-5035 Qing Compressor(基于 JUCE 8.0.13 的 VST3 插件)同时支持 CLAP 格式
- **现状**:macOS CLAP **完全可用**(编译通过,REAPER/Bitwig 正常显示完整 GUI);Windows CLAP **有 High-DPI 裁切 bug**(只显示左上 1/4)
- **根因已定位**(逐帧调用链分析),**修复方案已写出但未实测**:`clap-juce-wrapper.cpp` 的 `guiGetSize()` 返回 JUCE 逻辑像素,被宿主按 CLAP 物理像素使用,200% DPI 时窗口尺寸差 4 倍
- **已向上游提交 PR 并被合并**(上游 main 已包含 CLAP 支持)
- **转交重点**:Windows DPI 修复是唯一遗留工作,方案在 §5,预计 45 分钟工作量

---

## 1. 项目背景

**DB-5035 Qing Compressor** 是建模 Rupert Neve 5035 通道条压缩模块的二极管压缩器插件(原 README 描述为 "diode compressor",由作者 Qing 用 Codex 开发,Plugin Doctor 校准 4 天 3 夜)。原生格式:VST3 / AAX / Standalone,JUCE 8.0.13。

**CLAP 迁移目标**:在保持 DSP 与 GUI 代码零改动的前提下,产出 CLAP 格式插件。CLAP(CLever Audio Plugin)是开源插件格式,Linux/跨平台生态友好,作者希望跟进。

### 仓库拓扑(重要!)

```
上游(Ziqing-Gu/DB-5035-Compressor)  ← 原作者,持续开发 UI/构建
   └── 你的 fork(Lennardxx0UnS/DB-5035-Compressor)
         └── 本地 clone(~/.hermes/... → ~/Documents/qing-compressor-pr)
               └── add-clap-support 分支 ← CLAP 工作线(本 archive 主题)
```

- 本地 remote 配置:`origin` 和 `myfork` 都指向 **Lennardxx0UnS/DB-5035-Compressor**(同一个 fork,重复条目,无害)
- **本地没有配置 upstream remote**(不指向 Ziqing-Gu)
- 上游于 **2026-07-02 合并了 PR #1**(`a656028 Merge pull request #1 from Lennardxx0UnS/add-clap-support`),CLAP 工作已进入上游 main
- 上游在合并后继续推进 54 个提交(拟物化 UI、Vintage/Classic 双界面、VST3/AU 构建、A/B workflow),**与 CLAP 无关**——上游收纳了 CLAP 但没有继续维护它,CLAP 长期维护责任在 fork 侧
- 上游没有 add-clap-support 分支,该分支是 fork 独有

---

## 2. 时间线

| 日期 | 事件 |
|------|------|
| 2026-06-14 | 从上游获取源码包 `source-vst3-aax-projucer-ui-fixes-20260614-194248` |
| 2026-06-18 | README 更新(fork 建立前后) |
| 2026-06-19 | CLAP 核心工作:`2cba9ff` 通过 clap-juce-extensions 加 CLAP 格式;`cd8557b` 加 submodule |
| 2026-06-20 | `166c478` 内嵌 clap-juce-extensions 源码(弃用 submodule,解决 Windows git 网络问题);**当天约 4 小时 Windows High-DPI 调试,11 次尝试全部无效,项目封存**;当晚评估确认根因 + 写出 fixed-scale 修复方案(未实测) |
| 2026-07-02 | 上游合并 PR #1,CLAP 进入上游 main |
| 2026-07-02 ~ 07-28 | 上游继续 54 个提交(纯 UI/构建方向) |
| 2026-08-01 | 本 archive 编写,项目转交 |

---

## 3. 已解决:macOS CLAP 支持 ✅

**路径**:clap-juce-extensions 桥接(free-audio 官方维护的 JUCE→CLAP 桥)

**CMake 改动(仅 4 行新增,在源包的 CMakeLists.txt)**:
```cmake
add_subdirectory(../clap-juce-extensions clap-juce-extensions)
clap_juce_extensions_plugin(TARGET DB5035Compressor CLAP_ID "com.codexaudio.qing-compressor" CLAP_FEATURES audio-effect stereo)
target_link_libraries(... clap_juce_extensions)
FORMATS VST3 AAX Standalone CLAP
```

**验证结果**:✅ macOS 编译通过(zero-warning zero-error,VST3/AAX/Standalone/CLAP 全通过),REAPER/Bitwig 正常显示完整 GUI。

**git 结构演进**:
1. `cd8557b` 用 submodule 引入 clap-juce-extensions
2. `166c478` 改为内嵌源码——**这是最终状态**,原因:Windows 上 git submodule 网络拉取失败(国内网络问题),内嵌后无网络依赖

**关键文件**:
- `source-vst3-aax-projucer-ui-fixes-20260614-194248/clap-juce-extensions/` — 内嵌的桥接库源码(上游文件树里此目录原封未动)
- `source-vst3-aax-projucer-ui-fixes-20260614-194248/clap-juce-extensions/src/wrapper/clap-juce-wrapper.cpp` — **CLAP wrapper 核心,所有 DPI 修复都只改这个文件**
- `source-vst3-aax-projucer-ui-fixes-20260614-194248/clap-juce-extensions/src/wrapper/clap-juce-mac.mm` — macOS 特定桥接

---

## 4. 未解决:Windows High-DPI 裁切(核心遗留)

### 4.1 症状

- Windows REAPER / Studio One 上,CLAP 插件只显示左上角 40-50% 内容(约 1/4 面积)
- 同一台机器上,**VST3 完全正常**
- Bitwig 上 CLAP 正常
- 用最小化 DPI Test 插件(1120×450 绿窗+红角标)在 REAPER 复现同样裁切 → **确认问题在 clap-juce-extensions wrapper 本身,与 Qing 的 UI 代码无关** ✅

### 4.2 根因(逐帧调用链分析,2026-06-20 确认)✅

环境:Windows 200% DPI,编辑器设计尺寸 1120×450。

```
帧 1  guiCreate():编辑器 setSize(1120, 450)——JUCE 逻辑像素;guiScaleFactor = 1.0(初始值)
帧 2  guiGetSize():返回 getBounds() = 1120×450
      ⚠️ CLAP 规范:Windows 用物理像素,macOS 用逻辑像素
      ⚠️ wrapper 返回的是 JUCE 逻辑像素,但宿主(REAPER)信任 CLAP 约定,
         把这当成物理像素 → 创建 1120×450 物理像素宿主窗口
帧 3  guiSetParent() → addToDesktop():JUCE 检测到 200% DPI,
      创建子窗口 = 1120×450 × 2.0 = 2240×900 物理像素
      → 子窗口(2240×900)塞进父窗口(1120×450)→ 只露出左上 1/4
```

**一句话根因**:`guiGetSize()` 返回了 JUCE 逻辑像素,被 REAPER 当成 CLAP 物理像素使用。200% DPI 时两者差 2 倍,窗口面积是实际需要的 1/4。

**为什么 VST3 正常**:JUCE 的 VST3 wrapper 有完整的 DPI 协商协议(`IPlugView::checkSizeConstraint()` / `onSize()`),REAPER 遵守该协议。而 clap-juce-extensions 的 CLAP wrapper 依赖宿主调 `guiSetScale()` 告知 DPI——**REAPER 不调**(CLAP 规范不强制),`guiScaleFactor` 恒为 1.0。

**wrapper 内部一致性 bug** ⚠️:同一个 wrapper 里 `convertToHostBounds()` 和 `guiAdjustSize()` 已正确使用 `guiScaleFactor` 做乘法转换,但 `guiGetSize()` 和 `guiSetSize()` 没用——这是 wrapper 自身的不一致。

### 4.3 经历过的尝试(11 次,全部无效)

| # | 位置 | 改动 | 结果 |
|---|------|------|------|
| 1 | PluginEditor.cpp | `getContentScale` 加 `jmin(1.0f)` 限制放大 | VST3 出现黑边,CLAP 仍裁切 → 撤回 |
| 2 | PluginEditor.cpp | `setSize` 乘 `getDesktopScaleFactor()` | 无变化 |
| 3 | PluginEditor.cpp | `getContentScale` Windows 分支除以 DPI | 无变化 |
| 4 | clap-juce-wrapper.cpp | `guiScaleFactor` 初始化为系统 DPI | 无变化(REAPER 不调 guiSetScale) |
| 5 | clap-juce-wrapper.cpp | `guiGetSize` 乘 `getDesktopScaleFactor()` | 无变化 |
| 6 | clap-juce-wrapper.cpp | `guiAdjustSize` 强制最小尺寸乘法 | 无变化 |
| 7 | clap-juce-wrapper.cpp | `getSizeToContainChild()` 乘 DPI | 无变化 |
| 8 | clap-juce-wrapper.cpp | `guiSetParent` 后 `guiRequestResize` | 无变化 |
| 9 | clap-juce-wrapper.cpp | `guiSetParent` 拒绝后强设 `setSize` | 无变化 |
| 10 | clap-juce-wrapper.cpp | `DllMain` 声明 DPI 感知 | 无变化 |
| 11 | clap-juce-wrapper.cpp | 加 `OutputDebugStringA` 诊断日志 | **DebugView 无 CLAP 输出** |

**为什么前 10 次无效**:大多在错误层修补——改 `guiAdjustSize`/resize 路径只影响 resize 约束,不动初始尺寸;改 PluginEditor 会影响 VST3;`getDesktopScaleFactor()` 在 `addToDesktop()` 之前返回 1.0,时机不对。唯一正确的层是 `guiGetSize()`/`guiSetSize()`(宿主拿第一帧尺寸的入口)。

**第 11 次的悬案**(未解决)⚠️:加了 `OutputDebugStringA` 但 DebugView 无任何输出。两种可能:(a) 改动没被编译进实际加载的二进制(REAPER 扫描路径/缓存问题);(b) 代码路径根本没走到。**验证方法在 §5 Step 1**——这是接手后第一件要做的事。

---

## 5. 修复方案:Fixed-Scale(已设计,未实测)❓

### 5.1 思路

放弃与宿主动态协商 DPI,直接在 wrapper 里用系统 DPI 硬编码 scale factor,让 `guiGetSize()` 报物理像素(说实话),`guiSetSize()` 收物理像素转逻辑。

### 5.2 三处改动(仅 clap-juce-wrapper.cpp,约 5 行实际代码)

**改动 ①**:初始化 `guiScaleFactor` 为系统 DPI(替换 `float guiScaleFactor = 1.0f;`,当前在文件约 2206 行)
```cpp
float guiScaleFactor = []() {
#if JUCE_WINDOWS
    return GetDpiForSystem() / 96.0f;   // 200% → 2.0
#else
    return 1.0f;
#endif
}();
```

**改动 ②**:`guiGetSize()` 报物理像素(逻辑 → 物理)
```cpp
*width  = (uint32_t)(b.getWidth()  * guiScaleFactor);   // 1120×2.0 = 2240
*height = (uint32_t)(b.getHeight() * guiScaleFactor);   // 450×2.0 = 900
```

**改动 ③**:`guiSetSize()` 收物理像素转逻辑(物理 → 逻辑)
```cpp
editorWrapper->setSize((int)(width / guiScaleFactor),
                       (int)(height / guiScaleFactor));
```

### 5.3 风险评估(设计时分析)

| 场景 | 结果 |
|------|------|
| Windows 200% + REAPER(当前 bug 场景) | 修复:宿主拿 2240×900 物理像素,JUCE 组件 1120×450 逻辑像素,匹配 |
| Windows 100% | `GetDpiForSystem()/96 = 1.0`,等于没改 |
| Windows 150% | 1.5x,同样正确 |
| Bitwig(原本正常) | Bitwig 调 `guiSetScale(2.0)` 会覆盖初始值,无冲突 |
| 多显示器拖拽(100%→200%) | ⚠️ scale factor 不动态更新(边缘场景,且 Bitwig 类宿主自行处理) |
| macOS | `#if JUCE_WINDOWS` 守卫,完全不碰 |

最坏情况:与现状一样显示不对,不会更差。

### 5.4 执行计划(45 分钟,原计划文件:`~/DifyReports/Plans/CLAP-fixed-scale-plan.md`)

```
Step 1 [前提]:验证新二进制确实被 REAPER 加载
  - 确认 REAPER 扫描的 .clap 路径(默认 C:\Program Files\Common Files\CLAP\ 和 %APPDATA%\REAPER\UserPlugins\CLAP\)
  - 在 guiSetParent 入口加 OutputDebugStringA("CLAP_WRAPPER_LOADED_v2")
  - DebugView 过滤 "CLAP" 验证出现;不出现 → 先解决路径/缓存,再改代码
Step 2:实施 §5.2 三处改动
Step 3:Windows 编译(清 build 目录!)
  cmake -S . -B build -G "Visual Studio 17 2022" -A x64 -DDB5035_FETCH_JUCE=OFF
  cmake --build build --config Release
Step 4:验证(REAPER + Studio One,测 100%/125%/150%/200% DPI)
Step 5:清理调试日志;若成功,可向 free-audio/clap-juce-extensions 提 PR
```

**Windows 编译关键参数**(原实验记录):VS2022 + `cmake -G "VS 17 2022" -A x64`,`DCMAKE_CXX_FLAGS=/utf-8`,`-DDB5035_FETCH_JUCE=OFF`(JUCE 已内嵌/缓存)。

**Windows 上必须清 build 目录重编**——之前多次改动"无效果"很可能因为增量编译没重编 wrapper,或 REAPER 加载了旧二进制。

---

## 6. 当前仓库状态(2026-08-01 实测)✅

- 分支:`add-clap-support`,HEAD = `166c478`("Embed clap-juce-extensions source — no submodule needed")
- **与远程 fork 完全同步**(origin/add-clap-support = 166c478,已 git fetch 验证)
- 工作区干净,无 stash
- `main` 分支本地领先远程 2 个提交(`2cba9ff`、`cd8557b`,均为 CLAP 提交)——**有意保留不推送**(CLAP 工作线走 add-clap-support,main 保持原样;这两个提交的实质内容已通过 PR #1 进入上游,历史意义而已)
- **wrapper 文件是原始状态**:`guiScaleFactor = 1.0f`,无 fixed-scale 改动,无 OutputDebugStringA 残留——11 次尝试的代码改动都没进 git(当时在 Windows 侧改的),fixed-scale 方案也从未落地
- 上游 main 已推进到 `f364d4c`(2026-07-28),fork main 落后上游 60 个提交,均与 CLAP 无关(见 §1)

---

## 7. 未解决问题清单(接手人核对)

| # | 问题 | 状态 | 说明 |
|---|------|------|------|
| 1 | Windows High-DPI 裁切 | ❌ 未修复 | 根因已定位(§4.2),方案已设计(§5),未实测 |
| 2 | DebugView 无输出 | ❓ 悬案 | 可能 REAPER 加载路径/缓存问题,或改动未编译(§4.3 #11) |
| 3 | 多显示器 DPI 切换 | ⚠️ 边缘 | fixed-scale 方案下 scale 不动态更新;宿主不调 guiSetScale 时无解 |
| 4 | CLAP 长期维护 | ⚠️ 责任在 fork | 上游收纳 CLAP 后不再维护(§1),clap-juce-extensions 上游更新需自行跟进 |
| 5 | JUCE 9.0 迁移 | 🔮 未来 | JUCE 9.0 将原生支持 CLAP(FORMATS 加 CLAP 即可),可彻底抛弃手写 wrapper——等正式版发布后评估 |

---

## 8. 转交注意事项

1. **只改一个文件**:所有 DPI 修复只动 `clap-juce-extensions/src/wrapper/clap-juce-wrapper.cpp`。不要改 PluginEditor.cpp(会影响 VST3)或别的 wrapper 文件。
2. **改完必须清 build 目录重编**,并确认 REAPER 加载的是新二进制(§5.4 Step 1)。
3. Windows 上测试时用 DebugView + `OutputDebugStringA` 验证代码路径真的执行了。
4. 上游(Ziqing-Gu)合并 PR #1 后继续的 54 个提交都是 UI/构建方向,与 CLAP 正交,合入无冲突风险;是否跟进上游由接手人决定,本地无 upstream remote。
5. 提交时只推 `add-clap-support` 分支,不动 main(与既有约定一致)。

---

## 9. 相关文件索引

| 文件 | 位置 |
|------|------|
| 本项目仓库 | `~/Documents/qing-compressor-pr/` |
| 源码包(含 clap-juce-extensions) | `~/Documents/qing-compressor-pr/source-vst3-aax-projucer-ui-fixes-20260614-194248/` |
| CLAP wrapper(唯一修改点) | `.../clap-juce-extensions/src/wrapper/clap-juce-wrapper.cpp` |
| 迁移记录(6月20日封存版) | `~/DifyReports/Inspire/CLAP-迁移记录.md` |
| Fixed-scale 执行计划 | `~/DifyReports/Plans/CLAP-fixed-scale-plan.md` |
| 上游仓库 | `https://github.com/Ziqing-Gu/DB-5035-Compressor` |
| fork 仓库 | `https://github.com/Lennardxx0UnS/DB-5035-Compressor` |

---

*文档结束。核心信息一句话:macOS CLAP 完成,Windows DPI 根因已明、方案在手、只差实测——接手人从 §5.4 Step 1 开始。*
