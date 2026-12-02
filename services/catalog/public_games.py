"""Explicit original-game distribution scope; not arbitrary native-code delivery."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_GAMES = {
    'nsa-2048-v1': {'slug': '2048', 'game_id': 'nsa-2048', 'library_name': 'libnsa_2048.so', 'name': '2048 · 数字花园', 'critical_startup_paths': ['RomFS/rules.tsv']},
    'nsa-fifteen-v1': {'slug': 'fifteen', 'game_id': 'nsa-fifteen', 'library_name': 'libnsa_fifteen.so', 'name': '十五格 · 滑块拼图', 'critical_startup_paths': ['RomFS/levels.txt']},
}

def source_digest(slug):
    folder = ROOT / 'android/native-games' / slug
    files = sorted([*(p for p in folder.iterdir() if p.suffix in ('.c', '.h')), folder.parent / 'touch_owner.h'])
    if len(files) == 1: return hashlib.sha256(files[0].read_bytes()).hexdigest()
    digest = hashlib.sha256()
    for file in files: digest.update(file.name.encode()); digest.update(hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()

def source_inventory():
    return [{'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'license': 'MIT'}
            for path in sorted({ROOT / 'android/native-games/touch_owner.h', *(path for game in PUBLIC_GAMES.values() for path in (ROOT / 'android/native-games' / game['slug']).iterdir() if path.suffix in ('.c', '.h') or path.name == 'LICENSE')})]
