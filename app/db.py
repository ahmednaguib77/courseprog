import sqlite3
from .paths import db_path

def get_conn():
    return sqlite3.connect(db_path())

def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0
        )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            age INTEGER NOT NULL,
            photo_path TEXT
        )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            duration_years INTEGER NOT NULL DEFAULT 0
        )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            year_taken INTEGER NOT NULL,
            certificate_received INTEGER NOT NULL DEFAULT 0,
            card_received INTEGER NOT NULL DEFAULT 0,
            replacement_requested INTEGER NOT NULL DEFAULT 0,
            certificate_image_path TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE,
            FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE RESTRICT
        )
        """)


        conn.commit()

def admin_exists() -> bool:
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT 1 FROM users WHERE is_admin = 1 LIMIT 1")
        return c.fetchone() is not None

def create_admin(username: str, password_hash: str):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, 1)",
            (username, password_hash),
        )
        conn.commit()

def get_user(username: str):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, username, password_hash, is_admin FROM users WHERE username = ?", (username,))
        return c.fetchone()

def customer_create(full_name: str, phone: str, age: int, photo_path: str | None):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO customers (full_name, phone, age, photo_path) VALUES (?, ?, ?, ?)",
            (full_name, phone, age, photo_path),
        )
        conn.commit()

def customer_update(customer_id: int, full_name: str, phone: str, age: int, photo_path: str | None):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "UPDATE customers SET full_name=?, phone=?, age=?, photo_path=? WHERE id=?",
            (full_name, phone, age, photo_path, customer_id),
        )
        conn.commit()

def customer_delete(customer_id: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("DELETE FROM customers WHERE id=?", (customer_id,))
        conn.commit()

def customer_search_contains(q: str):
    q = (q or "").strip()
    with get_conn() as conn:
        c = conn.cursor()
        if q == "":
            c.execute("SELECT id, full_name, phone, age, photo_path FROM customers ORDER BY full_name LIMIT 200")
        else:
            like = f"%{q}%"
            c.execute(
                """
                SELECT id, full_name, phone, age, photo_path
                FROM customers
                WHERE full_name LIKE ? OR phone LIKE ?
                ORDER BY full_name
                LIMIT 200
                """,
                (like, like),
            )
        return c.fetchall()

def customer_get(customer_id: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "SELECT id, full_name, phone, age, photo_path FROM customers WHERE id=?",
            (customer_id,),
        )
        return c.fetchone()


def course_create(name: str, duration_years: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO courses (name, duration_years) VALUES (?, ?)",
            (name, int(duration_years)),
        )
        conn.commit()

def course_update(course_id: int, name: str, duration_years: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "UPDATE courses SET name=?, duration_years=? WHERE id=?",
            (name, int(duration_years), int(course_id)),
        )
        conn.commit()

def course_delete(course_id: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("DELETE FROM courses WHERE id=?", (int(course_id),))
        conn.commit()

def course_list_all():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT id, name, duration_years FROM courses ORDER BY name")
        return c.fetchall()

def enrollment_create(customer_id: int, course_id: int, year_taken: int,
                      certificate_received: int, card_received: int, replacement_requested: int,
                      certificate_image_path: str | None):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO enrollments
            (customer_id, course_id, year_taken, certificate_received, card_received, replacement_requested, certificate_image_path)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (int(customer_id), int(course_id), int(year_taken),
             int(bool(certificate_received)), int(bool(card_received)), int(bool(replacement_requested)),
             certificate_image_path),
        )
        conn.commit()

def enrollment_update(enrollment_id: int, customer_id: int, course_id: int, year_taken: int,
                      certificate_received: int, card_received: int, replacement_requested: int,
                      certificate_image_path: str | None):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            """
            UPDATE enrollments
            SET customer_id=?, course_id=?, year_taken=?,
                certificate_received=?, card_received=?, replacement_requested=?,
                certificate_image_path=?
            WHERE id=?
            """,
            (int(customer_id), int(course_id), int(year_taken),
             int(bool(certificate_received)), int(bool(card_received)), int(bool(replacement_requested)),
             certificate_image_path, int(enrollment_id)),
        )
        conn.commit()

def enrollment_delete(enrollment_id: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("DELETE FROM enrollments WHERE id=?", (int(enrollment_id),))
        conn.commit()

def enrollments_by_customer(customer_id: int):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            """
            SELECT e.id, e.year_taken, e.certificate_received, e.card_received, e.replacement_requested,
                   e.certificate_image_path,
                   c.id, c.name, c.duration_years
            FROM enrollments e
            JOIN courses c ON c.id = e.course_id
            WHERE e.customer_id = ?
            ORDER BY e.year_taken DESC, e.id DESC
            """,
            (int(customer_id),),
        )
        return c.fetchall()
    

def customers_needing_renewal(current_year: int):
    """
    يرجع العملاء اللي عندهم اشتراك انتهى (duration_years > 0)
    """
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            """
            SELECT
                cu.id, cu.full_name, cu.phone, cu.age,
                co.name, co.duration_years,
                e.year_taken,
                (e.year_taken + co.duration_years) AS expires_year
            FROM enrollments e
            JOIN customers cu ON cu.id = e.customer_id
            JOIN courses co ON co.id = e.course_id
            WHERE co.duration_years > 0
              AND (e.year_taken + co.duration_years) <= ?
            ORDER BY expires_year ASC, cu.full_name
            """,
            (int(current_year),),
        )
        return c.fetchall()

def export_all_customers():
    with get_conn() as conn:
        c = conn.cursor()
        return c.execute(
            "SELECT id, full_name, phone, age, photo_path FROM customers ORDER BY id"
        ).fetchall()

def export_all_courses():
    with get_conn() as conn:
        c = conn.cursor()
        return c.execute(
            "SELECT id, name, duration_years FROM courses ORDER BY id"
        ).fetchall()

def export_all_enrollments():
    with get_conn() as conn:
        c = conn.cursor()
        return c.execute("""
            SELECT
              e.id, e.customer_id, e.course_id, e.year_taken,
              e.certificate_received, e.card_received, e.replacement_requested,
              e.certificate_image_path, e.created_at
            FROM enrollments e
            ORDER BY e.id
        """).fetchall()

def user_list():
    with get_conn() as conn:
        c = conn.cursor()
        return c.execute(
            "SELECT id, username, is_admin FROM users ORDER BY username"
        ).fetchall()

def user_set_password(username: str, password_hash: str):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("UPDATE users SET password_hash=? WHERE username=?", (password_hash, username))
        conn.commit()
        return c.rowcount

def user_create(username: str, password_hash: str, is_admin: int = 0):
    with get_conn() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO users(username, password_hash, is_admin) VALUES(?,?,?)",
            (username, password_hash, int(is_admin)),
        )
        conn.commit()
        return c.lastrowid
