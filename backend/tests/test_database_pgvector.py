from sqlalchemy import text

from app.core.database import SessionLocal, check_database_connection


def test_postgres_connection_and_pgvector_extension():
    db = SessionLocal()
    try:
        db_ok, pgvector_ok, detail = check_database_connection(db)
        assert db_ok is True, f"Database connection failed: {detail}"
        assert pgvector_ok is True, "pgvector extension is not enabled"

        dist = db.execute(
            text("SELECT '[1,2,3]'::vector <=> '[1,2,4]'::vector AS d")
        ).scalar_one()
        assert 0.0 < float(dist) < 0.1
    finally:
        db.close()


def test_alembic_version_and_tables_exist():
    db = SessionLocal()
    try:
        rev = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert rev == "0004_remediation_approvals"

        tables = {
            row[0]
            for row in db.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).fetchall()
        }
        assert {
            "incidents",
            "tool_executions",
            "documents",
            "document_chunks",
            "remediation_approvals",
            "remediation_audit_logs",
        }.issubset(tables)
    finally:
        db.close()
