def create_user_table(conn):
    """Create the users table if it is not there yet."""
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT DEFAULT 'user'
        )
    """)

    cur.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cur.fetchall()]

    # Add new columns without affecting existing accounts.
    for column in ("email", "first_name", "last_name"):
        if column not in columns:
            cur.execute(f"ALTER TABLE users ADD COLUMN {column} TEXT")

    # Prevent different accounts from using the same email
    cur.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
        ON users(email)
        WHERE email IS NOT NULL AND email != ''
    """)

    conn.commit()