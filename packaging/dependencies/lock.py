"""Regenerate platform locks without downloading Python or starting virtualization."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
TARGETS = {
    'windows-py314': ('desktop.in', '3.14', 'x86_64-pc-windows-msvc'),
    'macos-py313': ('desktop.in', '3.13', 'x86_64-apple-darwin'),
    'linux-py313': ('core.in', '3.13', 'x86_64-manylinux_2_34'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uv', default='uv')
    parser.add_argument('--target', choices=[*TARGETS, 'all'], default='all')
    args = parser.parse_args()
    if subprocess.check_output([args.uv, '--version'], text=True).split()[1] != '0.13.11': raise ValueError('Use the reviewed uv 0.13.11 resolver')
    env = {**os.environ, 'UV_CACHE_DIR': str(ROOT / 'tools/hall/uv-cache'), 'UV_PYTHON_DOWNLOADS': 'never', 'UV_NO_CONFIG': '1',
           'MACOSX_DEPLOYMENT_TARGET': '14.0'}
    for name, (source, python, platform) in TARGETS.items():
        if args.target not in ('all', name): continue
        subprocess.run([args.uv, 'pip', 'compile', 'packaging/dependencies/' + source, '--python-version', python,
            '--python-platform', platform, '--generate-hashes', '--only-binary', ':all:', '--no-managed-python', '--no-python-downloads',
            '--default-index', 'https://pypi.org/simple', '--output-file', 'packaging/dependencies/requirements-' + name + '.lock', '--no-header', '--quiet'],
            cwd=ROOT, env=env, check=True)


if __name__ == '__main__': main()
