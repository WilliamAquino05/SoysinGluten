from database import engine
from sqlalchemy import text
import traceback

try:
    with engine.begin() as conn:
        res = conn.execute(text("INSERT INTO products (name, price, unit) VALUES ('__TEST__', 1.23, 'u') RETURNING id"))
        row = res.fetchone()
        print('INSERT returned:', row)
except Exception:
    traceback.print_exc()