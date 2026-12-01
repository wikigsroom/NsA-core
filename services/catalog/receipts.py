"""Authenticated encryption for durable HTTP replay receipts, bound to their key."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select
from .contracts import strict_json
from .crypto import canonical
from .db import Record, change

FORMAT = 'nsa-receipt-aes256gcm-v1'
DOMAIN = b'NSA/http-receipt/v1\0'


class ReceiptCipher:
    def __init__(self, secret: bytes):
        if len(secret) < 32:
            raise ValueError('A service secret of at least 32 bytes is required')
        self.cipher = AESGCM(hmac.new(secret, DOMAIN, hashlib.sha256).digest())

    def seal(self, binding: str, response):
        nonce = os.urandom(12)
        encrypted = self.cipher.encrypt(nonce, canonical(response), DOMAIN + binding.encode('ascii'))
        return {'format': FORMAT, 'payload': base64.b64encode(nonce + encrypted).decode('ascii')}

    @staticmethod
    def encrypted(value):
        return isinstance(value, dict) and value.get('format') == FORMAT

    def open(self, binding: str, value):
        if not self.encrypted(value):
            raise ValueError('A legacy receipt must be migrated before replay')
        try:
            raw = base64.b64decode(value['payload'], validate=True)
            if not 28 <= len(raw) <= 8 * 1024 * 1024:
                raise ValueError('Invalid receipt length')
            return strict_json(self.cipher.decrypt(raw[:12], raw[12:], DOMAIN + binding.encode('ascii')), 8 * 1024 * 1024)
        except (InvalidTag, KeyError, TypeError, UnicodeError) as error:
            raise ValueError('Receipt authentication failed') from error

    def replay(self, db, row):
        saved = row.data()
        if not self.encrypted(saved.get('response')):
            saved['response'] = self.seal(row.identity, saved.get('response'))
            change(db, row, row.revision, saved)
        return self.open(row.identity, saved['response'])


def migrate_receipts(sessions, cipher: ReceiptCipher):
    """Bounded explicit migration; leave expiry, owner, request digest and response intact."""
    last = ''
    converted = 0
    while True:
        with sessions.begin() as db:
            batch = list(db.scalars(select(Record).where(Record.kind == 'idempotency', Record.identity > last)
                                    .order_by(Record.identity).limit(100)))
            if not batch:
                return converted
            for row in batch:
                saved = row.data()
                if 'response' in saved and not cipher.encrypted(saved['response']):
                    saved['response'] = cipher.seal(row.identity, saved['response'])
                    change(db, row, row.revision, saved)
                    converted += 1
            last = batch[-1].identity
