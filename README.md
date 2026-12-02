# 本地音频无损转换

单文件 Python 脚本，将 MP3、NCM、FLAC、M4A 等常见音频转换为 WAV。
不调用大模型，不上传音频。当前支持 macOS / Linux（使用 POSIX 文件锁），Windows 原生暂不支持。

## 音频放在哪里

把原始音频放在自己用户目录的“音乐”（Music 或 music）文件夹下的“网易云音乐”或“QQ音乐”文件夹。
无需把音频移到代码文件夹，也无需在代码里填写自己的用户名。

脚本自动扫描以下实际存在的目录及其子目录，不存在的目录自动忽略：

- `~/Music/网易云音乐`
- `~/Music/QQ音乐`
- `~/music/网易云音乐`
- `~/music/QQ音乐`
- `~/音乐/网易云音乐`
- `~/音乐/QQ音乐`

`~` 表示当前用户的个人文件夹。多个目录都存在时会一起扫描，相同实际路径只扫描一次。
中文界面显示的“音乐”可能实际叫 `Music`，无需改名。

所有结果统一保存到第一个匹配音源目录的同级 `WAV` 文件夹，依次优先使用 `~/Music/WAV`、`~/music/WAV`、`~/音乐/WAV`。
如果所有候选音源目录都不存在，脚本会报错：请先创建其中一个并放入音频，或按下文指定自定义路径。

**每次运行会永久删除音源目录及其子目录中的 `.lrc` 歌词文件，原始音频保留。**
支持 MP3、NCM、FLAC、M4A 等常见格式；QQ音乐的 QMC 等专有加密格式暂不支持。

## 自定义音源路径（可选）

以下命令在代码所在文件夹的终端中执行。引号内换成自己真实存在的路径；路径带空格或中文时也保留引号。

临时指定一个音源目录：

```bash
python3 _conver_wav.py "/Volumes/移动硬盘/我的歌曲"
```

指定多个音源目录和输出目录：

```bash
python3 _conver_wav.py "$HOME/Music/网易云音乐" "$HOME/Music/QQ音乐" --output "$HOME/Music/WAV"
```

命令行传入的音源目录会替换本次默认扫描范围，不会自动追加默认目录；显式指定的目录必须全部存在。
`$HOME` 自动对应当前用户，不用修改用户名。仅指定音源时，输出仍使用默认 WAV 路径。

如果希望以后不再输入路径，用文本编辑器打开 `_conver_wav.py`，找到：

```python
MP3_DIRECTORIES, WAV_DIRECTORY = default_directories(Path.home())
```

保留这行，在它下面添加以下内容，即可在默认扫描范围之外增加目录：

```python
MP3_DIRECTORIES.append(Path("/Volumes/移动硬盘/我的歌曲"))
```

如果只想扫描自定义目录，将上述默认配置行替换为：

```python
MP3_DIRECTORIES = [
    Path.home() / "Music" / "网易云音乐",
    Path("/Volumes/移动硬盘/我的歌曲"),
]
WAV_DIRECTORY = Path.home() / "Music" / "WAV"
```

每个目录写一行，删除不需要的示例路径；保存后照常运行。自定义配置中填写的目录必须存在。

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


## 用户下载和日常运行

公开仓库可以不登录 GitHub 下载，不需要安装 Git。私有仓库需要账号和访问权限。

### 第一次：下载代码并安装环境

1. 打开本仓库网页，点击 `Code` → `Download ZIP`，双击 ZIP 解压。
2. 打开解压后的文件夹，找到 `_conver_wav.py` 和 `install_dependencies.sh`。代码文件夹可以放在任意位置，音频仍放在上文的音乐目录里。
3. 打开 Mac 的“终端”，输入 `cd `（cd 后面留一个空格），将**包含这两个脚本的文件夹**从访达拖入终端，按回车。这样不用手写路径。
4. 复制下面命令并按回车，等待安装完成：

```bash
bash install_dependencies.sh
```

按提示输入电脑密码（输入时不显示字符属正常现象），如提示安装命令行工具则按提示完成。

### 日常运行

将新增歌曲放入上文的“网易云音乐”或“QQ音乐”目录。
在终端中按上面的 `cd ` 加拖入代码文件夹的方法进入脚本目录，再运行：

```bash
python3 _conver_wav.py
```

新增音频转换到 WAV，历史 WAV 跳过。以后无需重复安装、登录 GitHub或重新下载代码。

也可以不用 `cd`：在终端输入 `python3 `（末尾留空格），将 `_conver_wav.py` **文件**拖入终端，按回车即可。

如果提示 `can't open file ... No such file or directory`，说明脚本路径不对，请使用拖入文件的方法。
如果终端找不到 Homebrew 安装的 Python，在脚本目录运行：

```bash
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH" python3 _conver_wav.py
```

### 更新程序

只有需要新功能或修复时才重新下载 ZIP，用新版替换代码文件。保留音乐目录中的 WAV 和 `.conversion-history.json`。
如果改过脚本中的自定义路径，更新代码前记下配置，再应用到新版。新增音频不需要更新程序。
