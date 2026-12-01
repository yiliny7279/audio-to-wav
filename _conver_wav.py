#!/usr/bin/env python3
"""本地增量转换音频为 WAV，递归删除 LRC"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

def default_directories(home):
    """兼容真实存在的英文/中文目录；不扫描不存在的候选目录。"""
    candidates = [home / name / service
                  for name in ('Music', 'music', '音乐')
                  for service in ('网易云音乐', 'QQ音乐')]
    sources = []
    for path in candidates:
        if path.is_dir() and not any(path.samefile(existing) for existing in sources):
            sources.append(path.resolve())
    sources = sources or [candidates[0]]
    return sources, sources[0].parent / 'WAV'


# 可在此手动增加目录；也可直接在命令行传入任意路径。
MP3_DIRECTORIES, WAV_DIRECTORY = default_directories(Path.home())
# MP3_DIRECTORIES.append(Path('/Volumes/移动硬盘/我的歌曲'))
AUDIO_EXTENSIONS = {'.mp3', '.ncm', '.flac', '.wav', '.m4a', '.aac', '.ogg',
                    '.opus', '.aif', '.aiff', '.alac', '.ape', '.wma', '.wv'}


def ensure_tools(names, install=True):
    """依赖齐全时完全离线；缺失时通过现有 Homebrew 安装。"""
    for name in names:
        if shutil.which(name):
            continue
        if not install or not shutil.which('brew'):
            raise ValueError(f'缺少 {name}。请先安装并加入 PATH；macOS 可安装 Homebrew '
                             '后重试：https://brew.sh')
        package = 'ffmpeg' if name == 'ffprobe' else name
        print(f'正在安装依赖：{package}（需要联网）', flush=True)
        subprocess.run(['brew', 'install', package], check=True)
        if not shutil.which(name):
            raise ValueError(f'安装后仍找不到 {name}，请检查 PATH')


def run(command):
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def pcm_codec(source):
    streams = json.loads(run([
        'ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_streams',
        '-of', 'json', str(source),
    ]))['streams']
    if not streams:
        raise ValueError('没有可解码的音轨')
    stream = streams[0]
    fmt = stream.get('sample_fmt', '')
    if fmt.startswith('dbl'):
        return 'pcm_f64le'
    if fmt.startswith('flt'):
        return 'pcm_f32le'
    bits = int(stream.get('bits_per_raw_sample') or stream.get('bits_per_sample') or 0)
    if not bits:
        bits = {'u8': 8, 's16': 16, 's32': 32, 's64': 64}.get(fmt.rstrip('p'), 0)
    if not bits:
        raise ValueError(f'无法确定采样精度：{fmt}')
    return next(codec for limit, codec in [(8, 'pcm_u8'), (16, 'pcm_s16le'),
                (24, 'pcm_s24le'), (32, 'pcm_s32le'), (64, 'pcm_s64le')] if bits <= limit)


def convert(source, target, staging, install=True):
    audio = source
    if source.suffix.lower() == '.ncm':
        ensure_tools(['ncmdump'], install)
        # 仅操作临时副本，原 NCM 不变。接口：https://github.com/taurusxin/ncmdump
        copy = staging / 'source.ncm'
        shutil.copy2(source, copy)
        run(['ncmdump', str(copy)])
        decoded = [p for p in staging.iterdir() if p.suffix.lower() in {'.mp3', '.flac'}]
        if len(decoded) != 1 or decoded[0].stat().st_size == 0:
            raise ValueError('NCM 解封装未生成有效音频，可能是损坏或不支持的 NCM')
        audio = decoded[0]
    temp_wav = staging / 'converted.wav'
    run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-xerror',
         '-i', str(audio), '-map', '0:a:0', '-c:a', pcm_codec(audio),
         '-rf64', 'auto', str(temp_wav)])
    # 不指定采样率或声道数；原子发布，绝不覆盖已存在文件。
    os.link(temp_wav, target)


def update(folders, output, install=True):
    manifest = output / '.conversion-history.json'
    history = json.loads(manifest.read_text()) if manifest.exists() else {}
    if not isinstance(history, dict) or not all(
        isinstance(k, str) and isinstance(v, str) and Path(v).name == v
        for k, v in history.items()
    ):
        raise ValueError('更新记录格式错误，请检查 .conversion-history.json')
    files = set()
    removed = failed = converted = skipped = 0
    for folder in folders:
        for base, dirs, names in os.walk(folder, followlinks=False):
            dirs[:] = sorted(d for d in dirs if not (Path(base) / d).is_symlink()
                             and (Path(base) / d).resolve() != output)
            for name in sorted(names):
                path = Path(base) / name
                if path.is_symlink() or not path.is_file():
                    continue
                if path.suffix.lower() == '.lrc':
                    try:
                        path.unlink()
                        removed += 1
                        print(f'已删除歌词：{path}')
                    except OSError as error:
                        failed += 1
                        print(f'删除失败：{path}（{error}）')
                elif path.suffix.lower() in AUDIO_EXTENSIONS:
                    files.add(path.resolve())
    owners = {name.casefold(): key for key, name in history.items()}
    for source in sorted(files):
        key = str(source)
        name = history.get(key, source.with_suffix('.wav').name)
        if name.casefold() in owners and owners[name.casefold()] != key:
            digest = hashlib.sha256(key.encode()).hexdigest()
            name = f'{source.stem[:80]}__{digest}.wav'
        target = output / name
        try:
            if target.is_file() and target.stat().st_size > 0:
                skipped += 1
                print(f'已存在，跳过：{name}')
            else:
                if target.exists():
                    raise ValueError('输出位置被目录或空文件占用，请先检查')
                with tempfile.TemporaryDirectory(prefix='.converting-', dir=output) as staging:
                    convert(source, target, Path(staging), install)
                converted += 1
                print(f'已转换：{source.name} → {name}')
            # 首次运行承接旧版已有 WAV；此后按源文件绝对路径追踪。
            history[key] = name
            owners[name.casefold()] = key
            pending = manifest.with_suffix('.tmp')
            pending.write_text(json.dumps(history, ensure_ascii=False, indent=2) + '\n')
            pending.replace(manifest)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            failed += 1
            detail = (error.stderr or str(error)).strip() if isinstance(error, subprocess.CalledProcessError) else str(error)
            print(f'失败：{source}（{detail}）')
    print(f'完成：转换 {converted} 个，跳过 {skipped} 个，删除 LRC {removed} 个，失败 {failed} 个。')
    return int(failed > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='*', type=Path, help='可选：临时指定多个音源目录')
    parser.add_argument('-o', '--output', type=Path, default=WAV_DIRECTORY,
                        help='WAV 输出目录，默认位于自动识别的音乐目录下')
    parser.add_argument('--no-install', action='store_true', help='不自动安装依赖（离线使用）')
    args = parser.parse_args()
    os.environ['PATH'] = os.pathsep.join(['/opt/homebrew/bin', '/usr/local/bin',
                                        '/home/linuxbrew/.linuxbrew/bin', os.environ.get('PATH', '')])
    folders = list(dict.fromkeys(p.expanduser().resolve() for p in (args.folders or MP3_DIRECTORIES)))
    output = args.output.expanduser().resolve()
    for folder in folders:
        if not folder.is_dir() or folder == output or output in folder.parents:
            parser.error(f'音源目录无效或位于 WAV 输出目录内：{folder}')
    try:
        ensure_tools(['ffmpeg', 'ffprobe'], not args.no_install)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.update.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('另一个更新任务正在运行，请等待其结束')
        try:
            return update(folders, output, not args.no_install)
        except (OSError, ValueError) as error:
            parser.error(str(error))


if __name__ == '__main__':
    raise SystemExit(main())
