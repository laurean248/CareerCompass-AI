from sqlalchemy import text
from database import test_connection, init_db, get_engine

ok, msg = test_connection()
print(msg)
if ok:
    init_db()
    with get_engine().connect() as conn:
        print("Tables:", [r[0] for r in conn.execute(text("SHOW TABLES"))])