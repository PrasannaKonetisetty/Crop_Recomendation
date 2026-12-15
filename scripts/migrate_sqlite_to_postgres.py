"""One-time, non-destructive migration of SQLite recommendation history to PostgreSQL.

Run from the project root after configuring .env and creating PostgreSQL database.
Existing PostgreSQL rows are retained. Rows with an ID already present are skipped.
"""
import sqlite3
from pathlib import Path

from sqlalchemy import text

from app.database import Base, SessionLocal, engine
from app.models import Recommendation

ROOT = Path(__file__).resolve().parent.parent
SQLITE_PATH = ROOT / "backups" / "crop_recommendations.db"


def main():
    if not SQLITE_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found: {SQLITE_PATH}. "
            "Restore backups/crop_recommendations.db from your original project."
        )

    source = sqlite3.connect(SQLITE_PATH)
    source.row_factory = sqlite3.Row

    try:
        rows = source.execute(
            "SELECT id, nitrogen, phosphorus, potassium, temperature, "
            "humidity, ph, rainfall, predicted_crop, created_at "
            "FROM recommendations ORDER BY id"
        ).fetchall()
    finally:
        source.close()

    # Ensure the target table exists before inserting the old records.
    Base.metadata.create_all(bind=engine)

    inserted = 0
    skipped = 0

    with SessionLocal() as db:
        for row in rows:
            exists = db.get(Recommendation, row["id"])
            if exists:
                skipped += 1
                continue

            record = Recommendation(
                id=row["id"],
                nitrogen=row["nitrogen"],
                phosphorus=row["phosphorus"],
                potassium=row["potassium"],
                temperature=row["temperature"],
                humidity=row["humidity"],
                ph=row["ph"],
                rainfall=row["rainfall"],
                predicted_crop=row["predicted_crop"],
                created_at=row["created_at"],
            )
            db.add(record)
            inserted += 1

        db.commit()
        # Explicit IDs must advance PostgreSQL's auto-increment sequence.
        db.execute(text(
            "SELECT setval(pg_get_serial_sequence('recommendations', 'id'), "
            "COALESCE((SELECT MAX(id) FROM recommendations), 1), "
            "(SELECT COUNT(*) > 0 FROM recommendations))"
        ))
        db.commit()

    print(f"Migration completed. Inserted: {inserted}; already existed: {skipped}.")


if __name__ == "__main__":
    main()
