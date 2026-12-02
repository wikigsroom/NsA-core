"""Trusted-edge integration helper. Reads Authorization from stdin, never argv."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
from catalog.regions import assertion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region', required=True, help='Trusted edge result, not player locale')
    parser.add_argument('--seconds', type=int, default=120)
    args = parser.parse_args()
    try:
        supplied = sys.stdin.buffer.read(2049).decode('utf-8').strip()
        if not supplied.startswith('Bearer ') or not 8 < len(supplied) <= 1024 or any(c in supplied for c in '\r\n'):
            raise ValueError()
        secret = os.environ.get('NSA_REGION_ASSERTION_SECRET', '').encode()
        print(assertion(secret, supplied, args.region, args.seconds))
        return 0
    except Exception:
        print('Region assertion rejected: check the trusted input and independent secret.', file=sys.stderr)
        return 1


if __name__ == '__main__': raise SystemExit(main())
