"""SQLite database setup and CRUD helper functions for the Student Management System."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3

# Store the SQLite database file in the same folder as this script.
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "students.db"


def get_db_connection() -> sqlite3.Connection:
    """Create and return a SQLite database connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    # Allow accessing columns by name (e.g., row["name"]) instead of index.
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session():
    """Safely open, commit/rollback, and close a database connection."""
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Initialize the database and create the students table if needed."""
    with db_session() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT,
                course TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def add_student(name: str, email: str, phone: str, course: str) -> int:
    """Add a new student record and return its new ID."""
    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO students (name, email, phone, course)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, phone, course),
        )
        return cursor.lastrowid


def get_all_students(search_query: str = "") -> list[sqlite3.Row]:
    """Return all students, optionally filtered by name, email, or course."""
    cleaned_query = search_query.strip()
    with db_session() as conn:
        if cleaned_query:
            pattern = f"%{cleaned_query}%"
            cursor = conn.execute(
                """
                SELECT id, name, email, phone, course, created_at
                FROM students
                WHERE name LIKE ?
                   OR email LIKE ?
                   OR course LIKE ?
                ORDER BY id DESC
                """,
                (pattern, pattern, pattern),
            )
        else:
            cursor = conn.execute(
                """
                SELECT id, name, email, phone, course, created_at
                FROM students
                ORDER BY id DESC
                """
            )
        return cursor.fetchall()


def get_student_by_id(student_id: int) -> sqlite3.Row | None:
    """Return one student by ID, or None if not found."""
    with db_session() as conn:
        cursor = conn.execute(
            """
            SELECT id, name, email, phone, course, created_at
            FROM students
            WHERE id = ?
            """,
            (student_id,),
        )
        return cursor.fetchone()


def update_student(
    student_id: int,
    name: str,
    email: str,
    phone: str,
    course: str,
) -> bool:
    """Update a student's details by ID. Returns True if a row was updated."""
    with db_session() as conn:
        cursor = conn.execute(
            """
            UPDATE students
            SET name = ?,
                email = ?,
                phone = ?,
                course = ?
            WHERE id = ?
            """,
            (name, email, phone, course, student_id),
        )
        return cursor.rowcount > 0


def delete_student(student_id: int) -> bool:
    """Delete a student by ID. Returns True if a row was deleted."""
    with db_session() as conn:
        cursor = conn.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,),
        )
        return cursor.rowcount > 0


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at: {DATABASE_PATH}")
