"""A request region is authority only after a credential-bound edge assertion."""
from __future__ import annotations
import hashlib
import re
import time
from .crypto import seal, unseal

CODE = re.compile(r'[A-Z]{2}')


def region_key(regions):
    if not regions:
        return ''
    if not isinstance(regions, list) or any(not isinstance(r, str) or not CODE.fullmatch(r) for r in regions):
        return '|!invalid|'  # Legacy unsupported values never become unrestricted.
    return '|' + '|'.join(sorted(set(regions))) + '|'


def permits(regions, region):
    key = region_key(regions)
    return not key or bool(region and CODE.fullmatch(region) and ('|' + region + '|') in key)


def assertion(secret: bytes, authorization: str, region: str, seconds: int = 120):
    if len(secret) < 32 or not CODE.fullmatch(region) or not 1 <= seconds <= 300:
        raise ValueError('Invalid trusted region assertion configuration')
    now = int(time.time())
    return seal(secret, {'purpose': 'NSA/region/v1', 'credential_sha256': hashlib.sha256(authorization.encode()).hexdigest(),
                         'region': region, 'issued_at': now, 'exp': now + seconds})


def resolve(secret: bytes, authorization: str, supplied: str):
    if not supplied:
        return None
    try:
        if len(secret) < 32 or len(supplied) > 2048:
            raise ValueError()
        data = unseal(secret, supplied)
        now = time.time()
        if (set(data) != {'purpose', 'credential_sha256', 'region', 'issued_at', 'exp'}
                or data['purpose'] != 'NSA/region/v1' or not CODE.fullmatch(data['region'])
                or type(data['issued_at']) is not int or type(data['exp']) is not int
                or not now - 300 <= data['issued_at'] <= now + 30
                or not data['issued_at'] < data['exp'] <= data['issued_at'] + 300
                or data['credential_sha256'] != hashlib.sha256(authorization.encode()).hexdigest()):
            raise ValueError()
        return data['region']
    except Exception:
        raise PermissionError('Trusted region assertion is invalid') from None
