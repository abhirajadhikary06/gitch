"""One-off migration: drop unique constraint on github_id."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from app.extensions import db
from sqlalchemy import text

app = create_app()
with app.app_context():
    with db.engine.connect() as conn:
        # Show all indexes
        result = conn.execute(text(
            "SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'github_accounts'"
        ))
        print("Current indexes:")
        for row in result:
            print(" ", row)

        # Drop unique index on github_id if it exists
        conn.execute(text("DROP INDEX IF EXISTS uq_github_accounts_github_id"))
        conn.execute(text("DROP INDEX IF EXISTS ix_github_accounts_github_id"))
        # Also handle constraint form
        conn.execute(text(
            "ALTER TABLE github_accounts DROP CONSTRAINT IF EXISTS uq_github_accounts_github_id"
        ))
        conn.execute(text(
            "ALTER TABLE github_accounts DROP CONSTRAINT IF EXISTS github_accounts_github_id_key"
        ))
        conn.commit()
        print("Done — unique constraint on github_id removed")
