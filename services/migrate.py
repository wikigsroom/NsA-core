"""Explicit schema bootstrap for PostgreSQL or local SQLite; run before production workers."""
from catalog.config import Settings
from catalog.db import migrate_schema, connect
from catalog.policy import initialize_policy_sequence
from catalog.receipts import ReceiptCipher, migrate_receipts

if __name__ == '__main__':
    settings = Settings.load()
    engine, sessions = connect(settings.database_url)
    migrate_schema(engine)
    initialize_policy_sequence(sessions)
    converted = migrate_receipts(sessions, ReceiptCipher(settings.secret))
    print(f'Schema projection version 3, region keys, shared snapshot generation and operational counters installed; encrypted {converted} legacy replay receipts. Immutable payloads and record revisions retained.')
