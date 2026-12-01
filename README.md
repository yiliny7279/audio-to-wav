# audio-to-wav

# 本地音频增量转换

单文件 Python 脚本，将 MP3、NCM、FLAC、M4A 等常见音频转换为 WAV。
不调用大模型，不上传音频。当前支持 macOS / Linux（使用 POSIX 文件锁），Windows 原生暂不支持。

## 运行

先准备 Python 3。下载本仓库后，在脚本所在目录运行：

```bash
python3 _conver_wav.py
```

默认自动识别以下实际存在的目录（两者都存在时均扫描）：

- `~/Music/网易云音乐`
- `~/音乐/网易云音乐`

输出到第一个匹配目录的同级 `WAV` 文件夹，优先使用 `~/Music/WAV`。
中文界面的显示名称不一定是磁盘实际路径；仅有 `~/Music` 时无需改成“音乐”。
两个候选目录都不存在时会报错，请通过命令行指定实际下载目录。
**每次运行会永久删除音源目录及其子目录中的 `.lrc` 文件。** 原音频保留。

无需编辑代码即可指定一个或多个音源目录和输出目录：

```bash
python3 _conver_wav.py "$HOME/Music/网易云音乐" "$HOME/Music/QQ音乐" --output "$HOME/Music/WAV"
```

长期默认路径可在脚本顶部的 `MP3_DIRECTORIES` 和 `WAV_DIRECTORY` 调整。

## 首次安装依赖（macOS）

在下载后的项目目录中运行一次：

```bash
bash install_dependencies.sh
```

此脚本安装 Homebrew（如果缺失）、Python 3、FFmpeg 和 ncmdump，支持 Apple Silicon 和 Intel Mac。
Homebrew 可能提示输入电脑密码或安装命令行工具，请按提示完成。安装不会转换音频或删除歌词。
如果已安装 Homebrew，也可以直接运行：

```bash
brew install python ffmpeg ncmdump
```

安装来源：[Homebrew](https://brew.sh/)、[ncmdump 配方](https://formulae.brew.sh/formula/ncmdump)。

## 依赖与网络

需要 FFmpeg（含 ffprobe）；遇到尚未转换的 NCM 时还需要 ncmdump。
缺少依赖时通过已安装的 Homebrew 自动安装；Homebrew 本身需先按 https://brew.sh 安装。
Linux 也可自行安装这些工具并加入 PATH。脚本运行前须已具备 Python 3，不能自行安装自己的解释器。

首次下载代码、安装依赖或拉取代码更新需要联网。音频转换本身离线，不要求 VPN。
GitHub 和软件包下载是否可访问取决于当地网络。禁用自动安装可运行：

```bash
python3 _conver_wav.py --no-install
```

## 增量规则与精度

- 已有非空 WAV 跳过，不重编码；首次运行承接旧版同名 WAV。
- WAV 下的 `.conversion-history.json` 记录源文件路径与输出名，请保留。
- 源文件路径不变时，即使替换了源文件也保留旧 WAV；要重新转换，请手动移走对应 WAV。
- 输出被删除时重新生成；失败项不记成功，下次重试。
- 多个源文件同名时自动添加路径摘要，避免覆盖。移动或重命名源文件会视作新的路径。
- 保持采样率、声道与解码精度；有损音源已经丢失的信息无法恢复。
- NCM 通过 https://github.com/taurusxin/ncmdump 解封装；损坏或不兼容的文件会报错。
- 未识别扩展名跳过；不是所有加密音频格式都受支持。


## 用户下载和运行

仓库页面点击 `Code` → `Download ZIP`，解压后在该文件夹打开终端。
首次运行：

```bash
bash install_dependencies.sh && python3 _conver_wav.py
```

后续每次更新音频：

```bash
python3 _conver_wav.py
```

如果终端找不到 Homebrew 安装的 Python，可使用：

```bash
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH" python3 _conver_wav.py
```
