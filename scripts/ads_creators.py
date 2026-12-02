"""Inventory creatives, sample video frames, and render a self-contained ads HTML."""
import argparse
from datetime import datetime, timezone
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
from urllib.parse import unquote, urlsplit

EXCLUDED = unicodedata.normalize('NFC', 'Đã lên Ads').casefold()
MEDIA = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.heic', '.avif', '.mp4', '.mov', '.m4v', '.webm', '.avi', '.mkv'}
DOCS = {'.txt', '.md', '.json', '.csv', '.pdf', '.docx', '.xlsx'}
ASSETS = Path(__file__).resolve().parent.parent / 'assets'


def excluded(name):
    return unicodedata.normalize('NFC', name).strip().casefold() == EXCLUDED


def local_path(value):
    if value.lower().startswith('file://'):
        parsed = urlsplit(value)
        value = unquote(parsed.path)
        if parsed.netloc and parsed.netloc.lower() != 'localhost':
            value = '//' + parsed.netloc + value
        elif os.name == 'nt' and re.match(r'^/[A-Za-z]:', value):
            value = value[1:]
    elif re.match(r'^https?://', value, re.I):
        raise ValueError('Expected a local folder path, UNC path, or file:// URL.')
    return Path(value).expanduser().absolute()


def guarded_path(value, directory=False):
    path = local_path(str(value))
    if any(excluded(part) for part in path.parts):
        raise ValueError('Path is inside excluded folder: Đã lên Ads')
    # Refuse junctions and symbolic links even if they resolve back within the tree.
    for part in [path, *path.parents]:
        if part.exists() and (part.is_symlink() or getattr(part.stat(follow_symlinks=False), 'st_file_attributes', 0) & 0x400):
            raise ValueError('Symlink/junction paths are not followed: ' + str(part))
    resolved = path.resolve(strict=True)
    if any(excluded(part) for part in resolved.parts):
        raise ValueError('Resolved path is inside excluded folder: Đã lên Ads')
    if directory and not resolved.is_dir():
        raise ValueError('Expected a folder: ' + str(path))
    return resolved


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def scan(root):
    root = guarded_path(root, directory=True)
    result = {'root': str(root), 'scanned_at': datetime.now(timezone.utc).isoformat(), 'files': [], 'skipped': [], 'errors': []}
    seen = {}

    def visit(folder):
        try:
            with os.scandir(folder) as entries:
                entries = sorted(entries, key=lambda e: e.name.casefold())
        except OSError as error:
            result['errors'].append({'path': str(folder), 'error': str(error)})
            return
        for entry in entries:
            # Prune by name BEFORE stat, is_dir, opening, or descending.
            if excluded(entry.name):
                result['skipped'].append({'path': str(Path(entry.path).relative_to(root)), 'reason': 'excluded_name'})
                continue
            try:
                stat = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or getattr(stat, 'st_file_attributes', 0) & 0x400:
                    result['skipped'].append({'path': str(Path(entry.path).relative_to(root)), 'reason': 'symlink_or_junction'})
                    continue
                path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    visit(path)
                    continue
                ext = path.suffix.lower()
                if not entry.is_file(follow_symlinks=False) or ext not in MEDIA | DOCS:
                    continue
                rel = path.relative_to(root)
                sha = digest(path)
                row = {'path': str(path), 'relative_path': str(rel), 'group_hint': rel.parts[0] if len(rel.parts) > 1 else root.name, 'kind': 'media' if ext in MEDIA else 'document', 'bytes': stat.st_size, 'sha256': sha}
                if sha in seen:
                    row['duplicate_of'] = seen[sha]
                else:
                    seen[sha] = str(rel)
                result['files'].append(row)
            except OSError as error:
                result['errors'].append({'path': entry.path, 'error': str(error)})
    visit(root)
    return result


def text(value):
    return escape(str(value), quote=True)


def string(value, label, required=False):
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(label + ' must be a nonempty string' if required else label + ' must be a string')
    return value


def notes(values):
    if not values:
        return ''
    if not isinstance(values, list) or any(not isinstance(x, str) for x in values):
        raise ValueError('notes must be an array of strings')
    return '<div class="notice">' + '<br>'.join(text(x) for x in values) + '</div>'


def field(label, value, vi=False):
    count = '' if vi else f'<span class="count">{len(value)} ký tự</span>'
    return f'<div class="field-group"><div class="field-label"><span>{label}</span><span class="label-actions">{count}<button class="copy-btn" type="button" data-copy aria-label="Sao chép {label}">Copy</button></span></div><div class="field-text{" vn" if vi else ""}">{text(value)}</div></div>'


def render_document(data):
    title = string(data.get('title'), 'title', True)
    groups = data.get('groups')
    if not isinstance(groups, list) or not groups:
        raise ValueError('groups must be a nonempty array')
    # Validate all content before creating a destination file.
    for group in groups:
        string(group.get('name'), 'group.name', True)
        variants = group.get('variants')
        if not isinstance(variants, list) or len(variants) != 3:
            raise ValueError('Each group requires exactly 3 variants')
        for variant in variants:
            for language in ('en', 'vi'):
                for key in ('primary', 'headline', 'description'):
                    string(variant.get(language, {}).get(key), language + '.' + key, True)
    css = (ASSETS / 'dashboard.css').read_text(encoding='utf-8')
    js = (ASSETS / 'dashboard.js').read_text(encoding='utf-8')
    parts = ['<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">', '<meta name="ads-creators-generator" content="skill-ads-creators">', '<title>' + text(title) + '</title><style>' + css + '</style></head><body>', '<header class="header"><h1>✨ ' + text(title) + '</h1><p>' + text(data.get('subtitle', 'Meta Ads · US English · Bản dịch Việt tham khảo')) + '</p><div class="header-info"><span class="info-badge"><b>' + str(len(groups)) + ' nhóm · ' + str(len(groups) * 3) + ' bộ nội dung</b></span><span class="info-badge">Copy từng trường hoặc cả bộ tiếng Anh</span></div></header><nav class="nav-tabs" role="tablist" aria-label="Nhóm creative">']
    for i, group in enumerate(groups):
        parts.append(f'<button class="tab-btn{" active" if i == 0 else ""}" id="tab-{i}" type="button" role="tab" aria-selected="{str(i == 0).lower()}" aria-controls="product-{i}" data-tab="{i}">{i + 1}. {text(group["name"])}</button>')
    parts.append('</nav><main class="container">')
    for i, group in enumerate(groups):
        url = string(group.get('url', ''), 'url')
        link = ''
        if url:
            parsed = urlsplit(url)
            link = '<a class="meta-link" href="' + text(url) + '" target="_blank" rel="noopener noreferrer">Mở trang sản phẩm ↗</a>' if parsed.scheme in ('http', 'https') and parsed.netloc else '<div class="meta-paths">' + text(url) + '</div>'
        parts.append(f'<section class="product-section{" active" if i == 0 else ""}" id="product-{i}" role="tabpanel" aria-labelledby="tab-{i}"><div class="product-meta-card"><div><div class="meta-title">{text(group["name"])}</div><div class="meta-paths">{text(group.get("source", ""))}</div>{link}</div><div class="meta-coupon">{text(group.get("offer", "Không chèn ưu đãi chưa xác minh"))}</div></div><div class="content-grid">')
        for j, variant in enumerate(group['variants']):
            parts.append(f'<article class="content-card"><div class="card-header"><div class="card-title">MẪU {j + 1} · {text(variant.get("angle", ""))}</div></div>')
            for key, label in [('primary', 'Primary Text · US English'), ('headline', 'Headline'), ('description', 'Description')]:
                parts.append(field(label, variant['en'][key]))
            parts.append('<div class="card-actions"><button class="copy-btn copy-all" type="button" data-copy-all>Copy cả bộ tiếng Anh</button></div><div class="section-divider">Bản dịch tiếng Việt · Tham khảo</div>')
            for key, label in [('primary', 'Primary Text · Tiếng Việt'), ('headline', 'Headline · Tiếng Việt'), ('description', 'Description · Tiếng Việt')]:
                parts.append(field(label, variant['vi'][key], True))
            parts.append('</article>')
        parts.append('</div>' + notes(group.get('notes', [])) + '</section>')
    parts.append('</main>' + notes(data.get('notes', [])) + '<footer class="footer">Skill_Ads_Creators · HTML ngoại tuyến · Chưa đăng quảng cáo</footer><div id="toast" class="toast" role="status" aria-live="polite"></div><div id="fallback" class="copy-fallback" role="dialog" aria-modal="true" aria-label="Sao chép thủ công" hidden><b>Nhấn Ctrl+C để sao chép nội dung đã chọn.</b><textarea id="fallback-text" readonly></textarea><button class="copy-btn" type="button" id="close-fallback">Đóng</button></div><script>' + js + '</script></body></html>')
    return '\n'.join(parts)


def render(root, content):
    root = guarded_path(root, directory=True)
    html = render_document(content)
    stamp = datetime.now().astimezone().strftime('%Y%m%d-%H%M%S')
    name = 'Meta_Ads_Content_' + stamp
    for index in range(1000):
        target = root / (name + (f'-{index}' if index else '') + '.html')
        try:
            with target.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(html)
            return target
        except FileExistsError:
            continue
    raise FileExistsError('Could not find an unused HTML filename')


def frames(video, out, ffmpeg=None):
    video = guarded_path(video)
    binary = ffmpeg or shutil.which('ffmpeg')
    if not binary:
        try:
            import imageio_ffmpeg
            binary = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            raise ValueError('FFmpeg missing. Pass --ffmpeg with an existing executable; nothing was installed.')
    probe = subprocess.run([str(binary), '-hide_banner', '-i', str(video)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    match = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', probe.stderr)
    if not match:
        raise ValueError('Could not determine video duration')
    h, m, s = map(float, match.groups())
    duration = h * 3600 + m * 60 + s
    if duration <= 0:
        raise ValueError('Invalid video duration')
    out = local_path(str(out))
    out.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(binary), '-hide_banner', '-loglevel', 'error', '-i', str(video), '-vf', f'fps={12 / duration},scale=360:-1,tile=4x3', '-frames:v', '1', '-q:v', '3', '-n', str(out)], capture_output=True, text=True, timeout=90)
    if result.returncode or not out.is_file():
        raise ValueError('Frame extraction failed: ' + result.stderr[-1000:])
    return {'contact_sheet': str(out), 'duration_seconds': duration, 'frames': 12, 'audio_transcribed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    s = subs.add_parser('scan'); s.add_argument('--root', required=True); s.add_argument('--out', required=True)
    r = subs.add_parser('render'); r.add_argument('--root', required=True); r.add_argument('--content', required=True)
    f = subs.add_parser('frames'); f.add_argument('--video', required=True); f.add_argument('--out', required=True); f.add_argument('--ffmpeg')
    args = parser.parse_args()
    try:
        if args.command == 'scan':
            result = scan(args.root)
            output = local_path(args.out)
            # Inventory is scratch; avoid adding a second deliverable into the source tree.
            if output.is_relative_to(Path(result['root'])):
                raise ValueError('Save inventory outside the source folder')
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps({'inventory': str(output), 'files': len(result['files']), 'skipped': len(result['skipped']), 'errors': len(result['errors'])}, ensure_ascii=False))
        elif args.command == 'render':
            data = json.loads(guarded_path(args.content).read_text(encoding='utf-8-sig'))
            print(str(render(args.root, data)))
        else:
            print(json.dumps(frames(args.video, args.out, args.ffmpeg), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
