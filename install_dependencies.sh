#!/bin/bash
# macOS 环境初始化；只需首次运行。不会执行音频转换或删除歌词。
set -euo pipefail
if [ "$(uname -s)" != Darwin ]; then
    echo '此安装脚本用于 macOS；Linux 请自行安装 Python 3、FFmpeg 和 ncmdump。' >&2
    exit 1
fi
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v brew >/dev/null 2>&1; then
    installer="$(mktemp -t audio-homebrew)"
    trap 'rm -f "$installer"' EXIT
    curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh -o "$installer"
    /bin/bash "$installer"
fi
brew install python ffmpeg ncmdump
for tool in python3 ffmpeg ffprobe ncmdump; do
    command -v "$tool"
done
echo '依赖安装完成。若新终端找不到命令，请按 Homebrew 安装提示配置 shellenv。'
