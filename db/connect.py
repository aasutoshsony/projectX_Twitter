# db/connect.py
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
import sys

load_dotenv()

def get_conn(): 
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL not set in environment")
    return psycopg2.connect(dsn)

if __name__ == "__main__":
    # quick check: python db/connect.py check
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("SELECT 1;")
            print("DB connection OK")
            cur.close()
            conn.close()
        except Exception as e:
            print("DB connection FAILED:", e)
            raise
