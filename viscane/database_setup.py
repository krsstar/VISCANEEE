from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from .extensions import db


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        pass


def initialize_database(app):
    with app.app_context():
        db.create_all()

        try:
            columns = [
                row[1] for row in db.session.execute(db.text("PRAGMA table_info(admin)"))
            ]
            if "role" not in columns:
                db.session.execute(
                    db.text("ALTER TABLE admin ADD COLUMN role VARCHAR(40) NOT NULL DEFAULT 'admin'")
                )
                db.session.commit()
        except Exception:
            db.session.rollback()

        try:
            user_columns = [
                row[1] for row in db.session.execute(db.text("PRAGMA table_info(user)"))
            ]
            address_columns = {
                "province": "ALTER TABLE user ADD COLUMN province VARCHAR(100) NOT NULL DEFAULT ''",
                "municipality": "ALTER TABLE user ADD COLUMN municipality VARCHAR(100) NOT NULL DEFAULT ''",
                "barangay": "ALTER TABLE user ADD COLUMN barangay VARCHAR(100) NOT NULL DEFAULT ''",
            }
            for column_name, statement in address_columns.items():
                if column_name not in user_columns:
                    db.session.execute(db.text(statement))
            db.session.commit()
        except Exception:
            db.session.rollback()

        try:
            user_columns = [
                row[1] for row in db.session.execute(db.text("PRAGMA table_info(user)"))
            ]
            if "archived" not in user_columns:
                db.session.execute(
                    db.text("ALTER TABLE user ADD COLUMN archived BOOLEAN NOT NULL DEFAULT 0")
                )
                db.session.commit()
        except Exception:
            db.session.rollback()

        try:
            user_columns = [
                row[1] for row in db.session.execute(db.text("PRAGMA table_info(user)"))
            ]
            if "created_at" not in user_columns:
                db.session.execute(
                    db.text("ALTER TABLE user ADD COLUMN created_at DATETIME")
                )
                db.session.execute(
                    db.text("UPDATE user SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL")
                )
                db.session.commit()
        except Exception:
            db.session.rollback()

        try:
            fk_rows = db.session.execute(text("PRAGMA foreign_key_list(scan)")).fetchall()
            needs_cascade = True
            for row in fk_rows:
                if row[2] == "user" and row[3] == "user_id" and str(row[6]).lower() == "cascade":
                    needs_cascade = False
                    break
            if needs_cascade and fk_rows:
                db.session.execute(text("PRAGMA foreign_keys=OFF"))
                db.session.execute(text("ALTER TABLE scan RENAME TO scan_old"))
                db.session.execute(text("""
                    CREATE TABLE scan (
                        id INTEGER PRIMARY KEY,
                        user_id INTEGER NOT NULL,
                        plot_name VARCHAR(80) NOT NULL,
                        grade VARCHAR(2) NOT NULL,
                        maturity_pct INTEGER NOT NULL,
                        status VARCHAR(20) NOT NULL,
                        created_at DATETIME NOT NULL,
                        FOREIGN KEY(user_id) REFERENCES user (id) ON DELETE CASCADE
                    )
                """))
                db.session.execute(text("""
                    INSERT INTO scan (id, user_id, plot_name, grade, maturity_pct, status, created_at)
                    SELECT id, user_id, plot_name, grade, maturity_pct, status, created_at
                    FROM scan_old
                """))
                db.session.execute(text("DROP TABLE scan_old"))
                db.session.execute(text("PRAGMA foreign_keys=ON"))
                db.session.commit()
        except Exception:
            db.session.rollback()
