import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData, Table
from sqlalchemy import select, func, text

load_dotenv()

mysql_engine = create_engine(
    os.environ["MYSQL_LOCAL_URL"]
)

postgres_engine = create_engine(
    os.environ["SUPABASE_URL"],
    pool_pre_ping=True
)

from database import Base
import models

tables = [
    "aboutusimages",
    "diffusion",
    "foundation",
    "homeimages",
    "midnight",
    "offeringsimages",
    "persephone",
    "resourcesimages"
]

expected = [8, 8, 13, 20, 7, 6, 16, 4]

# Create tables in Supabase using existing models
Base.metadata.create_all(bind=postgres_engine)

mysql_metadata = MetaData()

with mysql_engine.connect() as source:
    with postgres_engine.begin() as target:

        for name, count in zip(tables, expected):

            source_table = Table(
                name,
                mysql_metadata,
                autoload_with=mysql_engine
            )

            target_table = Base.metadata.tables[name]

            existing = target.execute(
                select(func.count()).select_from(target_table)
            ).scalar_one()

            if existing:
                raise RuntimeError(
                    f"{name} already contains data."
                )

            rows = source.execute(
                select(source_table)
            ).mappings().all()

            if len(rows) != count:
                raise RuntimeError(
                    f"Unexpected row count in {name}"
                )

            if rows:
                target.execute(
                    target_table.insert(),
                    [dict(row) for row in rows]
                )

            # Synchronize PostgreSQL ID sequence
            target.execute(text(f"""
                SELECT setval(
                    pg_get_serial_sequence(
                        '{name}', 'id'
                    ),
                    COALESCE(MAX(id), 1),
                    MAX(id) IS NOT NULL
                )
                FROM "{name}"
            """))

            print(f"{name}: {len(rows)} rows copied")

print("Migration completed successfully!")