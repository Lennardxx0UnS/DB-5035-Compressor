# DB-5035 CLAP 三平台编译指南

本文只构建 **CLAP**，不构建 VST3、AAX 或 Standalone。适用于希望验证源码、制作本地测试包或参与 CLAP 适配的贡献者。

支持的目标：

| 平台 | 架构 | 产物 |
|---|---|---|
| Windows | x86_64 | `DB-5035 Qing Compressor.clap` |
| macOS | Universal 2（arm64 + x86_64） | `DB-5035 Qing Compressor.clap` bundle |
| Linux | x86_64 | `DB-5035 Qing Compressor.clap` |

当前构建固定使用：

- JUCE `9.0.0`
- clap-juce-extensions `54b3c3268ab6721a7afeef813c9e1ce43a3d0fcd`，另含本项目的 GUI/DPI 修复
- CLAP SDK `1.2.7`，提交 `29ffcc273be7c7c651f6c9953b99e69700e2387a`
- clap-helpers `a61bcdf0ecc2c8db1e80bfe8bf9cb7e8d9fd2bbc`

## 1. 最省事的验证方式：GitHub Actions

如果不想安装本地工具链，尤其是 Windows 电脑没有空间安装 MSVC 或 Visual Studio，可直接使用仓库内的 **Build CLAP (Windows, macOS, Linux)** 工作流。

1. Fork 本仓库并打开 Fork 的 **Actions** 页面。
2. 启用 Actions，选择 **Build CLAP (Windows, macOS, Linux)**。
3. 点击 **Run workflow**。
4. 等待 Windows、macOS、Linux 三个 job 全部通过。
5. 在本次运行的 **Artifacts** 区域下载对应平台压缩包。

工作流只构建 `DB5035Compressor_CLAP`，并在每个平台实际加载二进制，检查：

- `clap_entry` 可以导出并初始化；
- plugin factory 能返回插件描述符；
- CLAP ID 为 `com.codexaudio.qing-compressor`；
- 名称为 `DB-5035 Qing Compressor`；
- `audio-effect` 和 `stereo` feature 均存在。

云端构建不会在你的电脑上安装 Visual Studio、MSVC、Windows SDK、Xcode、CMake 或 Linux 开发包。

## 2. 本地构建的通用准备

以下命令都从仓库根目录执行。

```bash
git clone <你的仓库地址>
cd DB-5035-Compressor
```

源码目录为：

```text
source-vst3-aax-projucer-ui-fixes-20260614-194248/vst3-juce
```

首次配置时，CMake 会联网下载固定版本的 JUCE。clap-juce-extensions、CLAP SDK 和 clap-helpers 已包含在仓库中，不需要初始化 Git submodule。

所有平台都使用这些选项：

```text
DB5035_FETCH_JUCE=ON
DB5035_CLAP_ONLY=ON
DB5035_COPY_PLUGIN_AFTER_BUILD=OFF
DB5035_ENABLE_VINTAGE_UI=ON
```

`DB5035_COPY_PLUGIN_AFTER_BUILD=OFF` 很重要：构建过程不会尝试将插件写进系统 CLAP 目录，也不需要管理员权限。

## 3. Windows x64

### 3.1 前置条件

本地编译需要下列任一套 MSVC 兼容环境：

- Visual Studio 2022，勾选 **Desktop development with C++**；或
- Visual Studio 2022 Build Tools，安装 MSVC、Windows SDK、C++ CMake tools。

还需要：

- Git
- CMake 3.22 或更高版本
- Python 3（仅用于构建后验证）

JUCE 9 不支持使用 MinGW 构建本项目。若电脑不能安装 MSVC/Visual Studio，请使用第 1 节的 GitHub Actions，不需要为了这次验证补装大型工具链。

### 3.2 配置与编译

在 PowerShell 中执行：

若使用 Visual Studio/Build Tools，建议从 **Developer PowerShell for VS 2022** 运行，确保 CMake 能找到 MSVC 和 Windows SDK。

```powershell
cmake -S .\source-vst3-aax-projucer-ui-fixes-20260614-194248\vst3-juce `
      -B .\build-clap-windows `
      -A x64 `
      -DDB5035_FETCH_JUCE=ON `
      -DDB5035_CLAP_ONLY=ON `
      -DDB5035_COPY_PLUGIN_AFTER_BUILD=OFF `
      -DDB5035_ENABLE_VINTAGE_UI=ON

cmake --build .\build-clap-windows `
      --target DB5035Compressor_CLAP `
      --config Release `
      --parallel 3
```

预期产物：

```text
build-clap-windows\DB5035Compressor_artefacts\Release\CLAP\DB-5035 Qing Compressor.clap
```

### 3.3 验证

```powershell
$plugin = Get-ChildItem `
  .\build-clap-windows\DB5035Compressor_artefacts\Release\CLAP `
  -Filter *.clap | Select-Object -First 1

python .\scripts\validate_clap.py $plugin.FullName
```

验证脚本应以退出码 `0` 结束，并显示正确的 ID、名称和 features。

### 3.4 安装和 GUI/DPI 实测

管理员级标准目录：

```text
C:\Program Files\Common Files\CLAP\
```

用户级标准目录：

```text
%LOCALAPPDATA%\Programs\Common\CLAP\
```

也可以将产物复制到宿主配置的自定义 CLAP 搜索目录。复制后让宿主重新扫描插件。

Windows GUI 发布前至少检查：

- 100%、125%、150%、200% 系统缩放；
- 宿主拖动缩放与固定比例缩放；
- 双显示器不同 DPI，窗口在另一块屏幕重新打开；
- 窗口视觉尺寸、鼠标命中位置和控件边界一致。

建议覆盖 REAPER、Studio One 和 Bitwig。当前 wrapper 将 CLAP WIN32 边界保持为物理像素，并优先采用宿主通过 `guiSetScale()` 提供的绝对缩放值；宿主未提供时才从父 HWND/系统 DPI 初始化，避免 CLAP scale 与 Windows DPI 被重复应用。

## 4. macOS Universal 2

### 4.1 前置条件

- 可运行当前 Xcode Command Line Tools 的 macOS
- Xcode Command Line Tools：`xcode-select --install`
- CMake 3.22 或更高版本
- Git
- Python 3

### 4.2 配置与编译

```bash
cmake -S source-vst3-aax-projucer-ui-fixes-20260614-194248/vst3-juce \
      -B build-clap-macos \
      -DDB5035_FETCH_JUCE=ON \
      -DDB5035_CLAP_ONLY=ON \
      -DDB5035_COPY_PLUGIN_AFTER_BUILD=OFF \
      -DDB5035_ENABLE_VINTAGE_UI=ON \
      -DCMAKE_BUILD_TYPE=Release \
      '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64'

cmake --build build-clap-macos \
      --target DB5035Compressor_CLAP \
      --config Release \
      --parallel 3
```

预期产物：

```text
build-clap-macos/DB5035Compressor_artefacts/Release/CLAP/DB-5035 Qing Compressor.clap
```

### 4.3 验证架构与 CLAP 描述符

```bash
PLUGIN='build-clap-macos/DB5035Compressor_artefacts/Release/CLAP/DB-5035 Qing Compressor.clap'
BINARY="$PLUGIN/Contents/MacOS/DB-5035 Qing Compressor"

lipo -archs "$BINARY"
python3 scripts/validate_clap.py "$PLUGIN"
```

`lipo` 输出应同时包含 `arm64` 和 `x86_64`。

### 4.4 安装

用户级目录：

```text
~/Library/Audio/Plug-Ins/CLAP/
```

```bash
mkdir -p "$HOME/Library/Audio/Plug-Ins/CLAP"
cp -R "$PLUGIN" "$HOME/Library/Audio/Plug-Ins/CLAP/"
```

系统级目录为 `/Library/Audio/Plug-Ins/CLAP/`，写入它需要管理员权限。

若本地宿主拒绝未签名的测试构建，可先做 ad-hoc 签名：

```bash
codesign --force --deep --sign - "$PLUGIN"
```

这只适合本机开发验证；公开分发仍需正式 Developer ID 签名和公证。

## 5. Linux x86_64（Ubuntu 24.04）

其他发行版可安装等价的编译器、CMake 及 JUCE 所需开发包。

### 5.1 安装依赖

```bash
sudo apt-get update
sudo apt-get install -y \
  build-essential cmake git python3 xvfb \
  libasound2-dev libjack-jackd2-dev ladspa-sdk \
  libfreetype-dev libfontconfig1-dev \
  libx11-dev libxcomposite-dev libxcursor-dev libxext-dev \
  libxinerama-dev libxrandr-dev libxrender-dev libxi-dev \
  libglu1-mesa-dev mesa-common-dev libegl-dev
```

### 5.2 配置与编译

```bash
cmake -S source-vst3-aax-projucer-ui-fixes-20260614-194248/vst3-juce \
      -B build-clap-linux \
      -DDB5035_FETCH_JUCE=ON \
      -DDB5035_CLAP_ONLY=ON \
      -DDB5035_COPY_PLUGIN_AFTER_BUILD=OFF \
      -DDB5035_ENABLE_VINTAGE_UI=ON \
      -DCMAKE_BUILD_TYPE=Release

cmake --build build-clap-linux \
      --target DB5035Compressor_CLAP \
      --parallel 3
```

预期产物：

```text
build-clap-linux/DB5035Compressor_artefacts/Release/CLAP/DB-5035 Qing Compressor.clap
```

### 5.3 验证

在桌面会话中：

```bash
python3 scripts/validate_clap.py \
  'build-clap-linux/DB5035Compressor_artefacts/Release/CLAP/DB-5035 Qing Compressor.clap'
```

在 CI、SSH 或没有图形显示的环境中：

```bash
xvfb-run -a python3 scripts/validate_clap.py \
  'build-clap-linux/DB5035Compressor_artefacts/Release/CLAP/DB-5035 Qing Compressor.clap'
```

### 5.4 安装

```bash
mkdir -p "$HOME/.clap"
cp 'build-clap-linux/DB5035Compressor_artefacts/Release/CLAP/DB-5035 Qing Compressor.clap' \
   "$HOME/.clap/"
```

系统级常用目录为 `/usr/lib/clap/`；开发验证优先使用 `~/.clap/`，避免 `sudo` 写入系统目录。

## 6. 使用已有 JUCE 源码，避免重复下载

如果已经有完整的 JUCE 9.0.0 源码，可关闭 FetchContent：

```bash
cmake -S source-vst3-aax-projucer-ui-fixes-20260614-194248/vst3-juce \
      -B build-clap \
      -DDB5035_FETCH_JUCE=OFF \
      -DDB5035_JUCE_PATH=/absolute/path/to/JUCE \
      -DDB5035_CLAP_ONLY=ON \
      -DDB5035_COPY_PLUGIN_AFTER_BUILD=OFF \
      -DDB5035_ENABLE_VINTAGE_UI=ON \
      -DCMAKE_BUILD_TYPE=Release
```

Windows PowerShell 中将 JUCE 路径写成例如：

```text
-DDB5035_JUCE_PATH=C:/src/JUCE
```

请确认该目录本身包含 JUCE 的顶层 `CMakeLists.txt`。为保持可复现性，建议严格使用 JUCE `9.0.0`。

## 7. 常见问题

### CMake 第一次配置卡在下载 JUCE

确认 GitHub 网络可用，或按第 6 节提供本地 JUCE 9.0.0 路径。下载完成后，后续构建通常会复用 `build-*` 目录中的依赖。

### 改了 wrapper，但宿主仍显示旧行为

删除对应的 `build-clap-*` 目录后重新配置和构建，并确认宿主加载的是刚复制的 `.clap`。随后清理宿主插件缓存或执行完整重扫。

### Windows 找不到生成器或 C++ 编译器

这是本机缺少 MSVC/Windows SDK，不是项目源码错误。空间不足时直接使用 GitHub Actions；不要尝试 MinGW。

### Linux 配置时报告 X11、ALSA、字体或 EGL 缺失

重新核对第 5.1 节的 `-dev` 软件包。发行版包名不同，需要安装对应的开发头文件，而不只是运行库。

### macOS 只生成了一个架构

删除 `build-clap-macos` 后重新配置，确保 `CMAKE_OSX_ARCHITECTURES` 的值完整保留为 `arm64;x86_64`，再用 `lipo -archs` 检查。

### 验证脚本通过，是否就能发布？

不能。脚本验证 CLAP ABI 入口和元数据，不代替真实宿主测试。发布前仍需检查：

- 插件扫描、创建、销毁和工程重载；
- 音频处理、自动化、状态保存/恢复；
- GUI 打开、关闭、缩放和调整窗口；
- Windows 多 DPI、macOS Retina、Linux X11 环境；
- 至少两个不同厂商的 CLAP 宿主。

## 8. 成功标准

一次可交付的三端验证应满足：

1. 三个平台都只构建 `DB5035Compressor_CLAP`；
2. `scripts/validate_clap.py` 在各平台返回成功；
3. macOS 二进制同时包含 arm64 和 x86_64；
4. 至少一个真实 CLAP 宿主能完成扫描、打开 GUI、处理音频和恢复工程；
5. Windows 完成多 DPI 与宿主缩放组合测试；
6. 发布压缩包只包含目标平台的 `.clap` 和必要说明，不混入构建缓存。

## 9. 参考资料

- [CLAP 官方入口头文件与三平台标准搜索路径](https://github.com/free-audio/clap/blob/main/include/clap/entry.h)
- [clap-juce-extensions 官方 CMake 用法](https://github.com/free-audio/clap-juce-extensions)
- [JUCE 官方最低构建要求](https://github.com/juce-framework/JUCE#minimum-system-requirements)
- [JUCE 官方兼容性变更说明（含 MinGW）](https://github.com/juce-framework/JUCE/blob/master/BREAKING_CHANGES.md)
