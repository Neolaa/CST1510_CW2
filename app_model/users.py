import sqlite3

import bcrypt


# ---- passwords (Week 9) -----------------------------------------------------

def generate_hash(password):
    """Turn a password into a bcrypt hash (returned as text)."""
    byte_password = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(byte_password, salt)
    return hashed.decode("utf-8")


def is_valid_hash(password, hashed):
    """True if the password matches the stored hash."""
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


def update_password(conn, username, new_password):
    """Updates a user's password after hashing the new password."""
    password_hash = generate_hash(new_password)
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET password_hash = ? WHERE username = ?",
        (password_hash, username)
    )
    conn.commit()



# ---- SQL: create, read, update, delete -------------------------------------

def add_user(conn, username, password_hash, role="user", email=None,
             first_name=None, last_name=None):
    """INSERT one user. Raises sqlite3.IntegrityError if the username is taken."""
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO users (username, password_hash, role, email, first_name, last_name) 
        VALUES (?, ?, ?, ?, ?, ?)""",
        (username, password_hash, role, email, first_name, last_name),
    )
    conn.commit()


def get_user(conn, username):
    """SELECT one user: (id, username, password_hash, role), or None."""
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone()

def get_user_by_email(conn, email):
    """Retrieves a user from the database using their email address"""
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    )
    return cur.fetchone()


def update_email(conn, username, new_email):
    """Update a user's email address if it is valid and available."""
    new_email = new_email.strip().lower()

    # Check the email format
    if not new_email or "@" not in new_email or "." not in new_email.split("@")[-1]:
        return False, "Please enter a valid email address."

    # Prevent another account from using the same email
    existing_user = get_user_by_email(conn, new_email)
    if existing_user and existing_user[1] != username:
        return False, "That email address is already in use."

    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE users SET email = ? WHERE username = ?",
            (new_email, username)
        )
        conn.commit()
        return True, "Email address updated successfully."

    except sqlite3.IntegrityError:
        return False, "That email address is already in use."
    

def change_password(conn, username, current_password, new_password):
    """Verify the current password and update it."""
    user = get_user(conn, username)

    if not user or not bcrypt.checkpw(
        current_password.encode("utf-8"), user[2].encode("utf-8")
    ):
        return False, "Current password is incorrect."

    if (len(new_password) < 8
        or not any(c.isupper() for c in new_password)
        or not any(c.islower() for c in new_password)
        or not any(c.isdigit() for c in new_password)
        or not any(c in "!@#$%^&*()_+-=" for c in new_password)
        or " " in new_password
    ):
        return False,"""Password must contain at least 8 characters, 
                        an uppercase letter, a lowercase letter, a number 
                        and a special character. Spaces are not allowed."""
    
    update_password(conn, username, new_password)
    return True, "Password updated successfully."


def get_all_users(conn):
    """SELECT every user."""
    cur = conn.cursor()
    cur.execute("SELECT * FROM users")
    return cur.fetchall()


def update_role(conn, username, new_role):
    """UPDATE one user's role."""
    cur = conn.cursor()
    cur.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, username))
    conn.commit()


def delete_user(conn, username):
    """DELETE one user. (Without the WHERE it would delete everybody!)"""
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()


# ---- register and log in (Week 9, now using the database) --------------------

def register_user(conn, username, password, email,
                  first_name="", last_name=""):
    """Add a new user. Returns (True or False, a message)."""

    # Tidying the input
    username = username.strip()
    email = email.strip().lower()
    first_name = first_name.strip()
    last_name = last_name.strip()

    # Validating everything before touching the database
    if not first_name or not last_name:
        return False, "Please enter your first and last name."
    if username == "":
        return False, "Username cannot be empty."
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return False, "Please enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if get_user_by_email(conn, email) is not None:
        return False, "That email address is already registered."

    try:
        add_user(conn, username, generate_hash(password), email=email,
                 first_name=first_name, last_name=last_name)
    except sqlite3.IntegrityError:          # the UNIQUE rule on username
        return False, "That username is already taken."
    return True, "Registered. You can log in now."


def login_user(conn, username, password):
    """Check a username and password. Returns (True or False, a message)."""
    user = get_user(conn, username.strip())
    if user is not None and is_valid_hash(password, user[2]):
        return True, "Welcome back!"
    return False, "Wrong username or password."      # same message for both problems


def migrate_users_file(conn, path):
    """Copy the users from the Week 9 users.txt into the database. Returns how many were added."""
    if not path.exists():
        return 0
    added = 0
    with open(path, "r") as file:
        for line in file:
            name, password_hash = line.strip().split(",", 1)
            if get_user(conn, name) is None:
                add_user(conn, name, password_hash)
                added += 1
    return added