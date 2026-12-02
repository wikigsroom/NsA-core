"""Independent signer identity/foreground service; never load the API environment."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
from hall_ops import load_environment
from signing.main import SignerSettings, create_signer_app
from catalog.crypto import Signer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['identity', 'serve'])
    parser.add_argument('--env-file', type=Path, required=True)
    args = parser.parse_args()
    try:
        load_environment(args.env_file)
        settings = SignerSettings.load()
        if args.command == 'identity':
            document = Signer(settings).public_document()
            key = document['keys'][0]
            print(json.dumps({'key_id': key['key_id'], 'public_key_sha256': hashlib.sha256(base64.b64decode(key['public_key_base64'], validate=True)).hexdigest(),
                              'public_document': document}, sort_keys=True))
        else:
            import uvicorn
            uvicorn.run(create_signer_app(settings), host=os.environ.get('NSA_SIGNER_BIND', '127.0.0.1'),
                        port=int(os.environ.get('NSA_SIGNER_PORT', '8090')), access_log=False)
    except Exception as error:
        print('Signer command failed (' + type(error).__name__ + '); inspect the private configuration locally.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__': raise SystemExit(main())
