
from sqlalchemy import inspect, text
from app.database import engine, Base
from app import models

# Create any missing tables
Base.metadata.create_all(bind=engine)

# Check existing columns
inspector = inspect(engine)
existing_columns = {
    column["name"]
    for column in inspector.get_columns("balls")
}

# Add missing columns safely
updates = {
    "striker": "VARCHAR(80) NOT NULL DEFAULT ''",
    "non_striker": "VARCHAR(80) NOT NULL DEFAULT ''",
    "dismissed_batter": "VARCHAR(80)",
    "dismissal_kind": "VARCHAR(40)",
}

with engine.begin() as connection:
    for name, definition in updates.items():
        if name not in existing_columns:
            connection.execute(
                text(f"ALTER TABLE balls ADD COLUMN {name} {definition}")
            )
            print(f"Added column: {name}")
        else:
            print(f"Already exists: {name}")

print("Database migration completed successfully!")
