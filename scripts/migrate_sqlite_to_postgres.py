import os
import sqlite3
import psycopg2

SQLITE_PATH = os.getenv('DATABASE_FILE', 'data/leads.db')
PG_URL = os.getenv('DATABASE_URL', '')

def migrate():
    if not PG_URL:
        print('DATABASE_URL not set. Aborting migration.')
        return

    if not os.path.exists(SQLITE_PATH):
        print(f'SQLite file not found: {SQLITE_PATH}')
        return

    print(f'Connecting to SQLite: {SQLITE_PATH}')
    s_conn = sqlite3.connect(SQLITE_PATH)
    s_cur = s_conn.cursor()

    print('Connecting to Postgres')
    p_conn = psycopg2.connect(PG_URL)
    p_cur = p_conn.cursor()

    p_cur.execute(
        """
        CREATE TABLE IF NOT EXISTS leads (
            id SERIAL PRIMARY KEY,
            company TEXT,
            email TEXT UNIQUE,
            phone TEXT,
            website TEXT,
            job_title TEXT,
            description TEXT,
            source_file TEXT,
            instagram_post TEXT,
            status TEXT DEFAULT 'new',
            is_valid_email BOOLEAN DEFAULT TRUE,
            sent_at TIMESTAMP NULL
        )
        """
    )

    s_cur.execute("SELECT company, email, phone, website, job_title, description, source_file, instagram_post, status, 1 FROM leads")
    rows = s_cur.fetchall()

    inserted = 0
    for row in rows:
        try:
            p_cur.execute(
                """
                INSERT INTO leads (company, email, phone, website, job_title, description, source_file, instagram_post, status, is_valid_email)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (email) DO NOTHING
                """,
                row
            )
            inserted += p_cur.rowcount
        except Exception as e:
            print(f'Skip row due to error: {e}')
            p_conn.rollback()
        else:
            p_conn.commit()

    print(f'Migration complete. Inserted {inserted} leads into Postgres.')

    s_conn.close()
    p_cur.close()
    p_conn.close()

if __name__ == '__main__':
    migrate()
