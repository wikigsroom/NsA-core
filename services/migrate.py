"""Explicit schema bootstrap for PostgreSQL or local SQLite; run before production workers."""
from catalog.config import Settings
from catalog.db import Base, connect
from catalog.policy import initialize_policy_sequence
from catalog.receipts import ReceiptCipher, migrate_receipts

if __name__ == '__main__':
    settings = Settings.load()
    engine, sessions = connect(settings.database_url)
    Base.metadata.create_all(engine)
    initialize_policy_sequence(sessions)
    converted = migrate_receipts(sessions, ReceiptCipher(settings.secret))
    print(f'Schema version 1 and policy sequence installed; encrypted {converted} legacy replay receipts. Existing expiry and records retained.')
