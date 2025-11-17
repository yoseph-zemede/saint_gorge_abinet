# database.py
"""
Database Management Module for Sunday School System

This module handles all database operations including:
- Database initialization and schema setup
- User authentication and management
- Student, course, and lesson data management
- Progress tracking and exam results
"""

import hashlib
import os
import shutil
import sqlite3
from datetime import datetime
from typing import List, Optional, Tuple


class DatabaseManager:
    """
    Manages SQLite database operations for the Sunday School Management System.
    """

    def __init__(self, db_name: str = "sunday_school.db") -> None:
        self.db_name = db_name
        self.conn: Optional[sqlite3.Connection] = None
        self.cursor: Optional[sqlite3.Cursor] = None
        self.init_database()

    def init_database(self) -> None:
        """Initialize SQLite database connection and create required tables."""
        try:
            self.conn = sqlite3.connect(self.db_name, check_same_thread=False)
            self.cursor = self.conn.cursor()
            self.cursor.execute("PRAGMA foreign_keys = ON")

            self._create_tables()
            self._create_default_admin()

        except sqlite3.Error as e:
            raise sqlite3.Error(f"Database initialization failed: {e}")

    def _create_tables(self) -> None:
        """Create all required database tables if they don't exist."""
        table_schemas = self._get_table_schemas()

        for table_sql in table_schemas:
            try:
                self.cursor.execute(table_sql)
            except sqlite3.Error as e:
                print(f"Error creating table: {e}")
                raise

        self.conn.commit()

    def _get_table_schemas(self) -> List[str]:
        """Return list of table creation SQL statements."""
        return [
            # Users table for authentication
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'admin',
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_login DATETIME
            )
            """,
            # Courses table for course management
            """
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                course_type TEXT DEFAULT 'single',
                lessons_per_day INTEGER DEFAULT 1
            )
            """,
            # Students table for tracking student information
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                registration_date DATE DEFAULT CURRENT_DATE,
                status TEXT DEFAULT 'Active',
                current_lesson_id INTEGER,
                current_course_id INTEGER,
                FOREIGN KEY (current_lesson_id) REFERENCES lessons (id) ON DELETE SET NULL,
                FOREIGN KEY (current_course_id) REFERENCES courses (id) ON DELETE SET NULL
            )
            """,
            # Lessons table for lesson organization within courses
            """
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER,
                name TEXT NOT NULL,
                days_required INTEGER,
                lesson_order INTEGER,
                can_take_multiple_per_day BOOLEAN DEFAULT FALSE,
                FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
                UNIQUE(course_id, lesson_order)
            )
            """,
            # Student progress table for tracking lesson completion and exams
            """
            CREATE TABLE IF NOT EXISTS student_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                lesson_id INTEGER,
                start_date DATE,
                exam_date DATE,
                exam_result TEXT,
                FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
                FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE
            )
            """,
        ]

    def _create_default_admin(self) -> None:
        """Create default admin user if no users exist in the database."""
        try:
            result = self.cursor.execute("SELECT COUNT(*) FROM users").fetchone()
            if result[0] == 0:
                default_password = "admin123"
                password_hash = self._hash_password(default_password)
                self.cursor.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                    ("admin", password_hash, "admin"),
                )
                self.conn.commit()
                print(
                    "Default admin user created: username='admin', password='admin123'"
                )
                print("WARNING: Change the default password in production environment!")
        except sqlite3.Error as e:
            print(f"Error creating default admin: {e}")

    # User Management Methods
    def _hash_password(self, password: str) -> str:
        """Hash a password using SHA-256 algorithm."""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_user(self, username: str, password: str) -> Optional[Tuple]:
        """Verify user credentials against the database."""
        try:
            print(f"🔍 Verifying user: {username}")  # Debug log

            password_hash = self._hash_password(password)
            print(f"🔑 Password hash generated")  # Debug log

            query = "SELECT id, username, role FROM users WHERE username = ? AND password_hash = ?"
            result = self._execute_safe_query(query, (username, password_hash))

            print(f"📋 Query result: {result}")  # Debug log

            # Return first result if exists, else None
            return result[0] if result else None

        except Exception as e:
            print(f"💥 Verification error: {e}")  # Debug log
            return None

    def update_last_login(self, user_id: int) -> bool:
        """Update the last login timestamp for a user."""
        success, _ = self.execute_update(
            "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
            (user_id,),
        )
        return success

    def create_user(
        self, username: str, password: str, role: str = "admin"
    ) -> Tuple[bool, str]:
        """Create a new user in the database."""
        # Validate input parameters
        if not username or not password:
            return False, "Username and password are required"

        if len(password) < 6:
            return False, "Password must be at least 6 characters long"

        if role not in ["admin", "manager"]:
            return False, "Role must be either 'admin' or 'manager'"

        password_hash = self._hash_password(password)
        return self.execute_update(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role),
        )

    def get_all_users(self) -> List[Tuple]:
        """Retrieve all users from the database."""
        return self._execute_safe_query(
            "SELECT id, username, role, created_date, last_login FROM users ORDER BY created_date DESC"
        )

    def delete_user(self, user_id: int) -> Tuple[bool, str]:
        """Delete a user from the database."""
        try:
            # Check if this is the last admin
            admin_count = self.cursor.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'admin'"
            ).fetchone()[0]

            user_role_result = self._execute_safe_query(
                "SELECT role FROM users WHERE id = ?", (user_id,)
            )

            if not user_role_result:
                return False, "User not found"

            user_role = user_role_result[0][0]

            # Prevent deletion of last admin user
            if user_role == "admin" and admin_count <= 1:
                return False, "Cannot delete the last admin user"

            # Execute deletion
            return self.execute_update("DELETE FROM users WHERE id = ?", (user_id,))

        except sqlite3.Error as e:
            return False, f"Database error deleting user: {str(e)}"

    # Database Operation Helpers
    def _execute_safe_query(self, query: str, params: Tuple = ()) -> List[Tuple]:
        """Execute a SELECT query safely with error handling."""
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Query execution error: {e}")
            return []

    def execute_query(self, query: str, params: Tuple = ()) -> List[Tuple]:
        """Execute a SELECT query and return results."""
        return self._execute_safe_query(query, params)

    def execute_update(self, query: str, params: Tuple = ()) -> Tuple[bool, str]:
        """Execute an UPDATE, INSERT, or DELETE query with proper error handling."""
        try:
            self.cursor.execute(query, params)
            self.conn.commit()

            if self.cursor.rowcount > 0:
                return True, "Operation completed successfully"
            else:
                return True, "Operation completed but no rows were affected"

        except sqlite3.IntegrityError as e:
            return self._handle_integrity_error(e)
        except sqlite3.Error as e:
            return False, f"Database error: {e}"

    def _handle_integrity_error(
        self, error: sqlite3.IntegrityError
    ) -> Tuple[bool, str]:
        """Handle database integrity errors with specific messages."""
        error_msg = str(error).lower()

        if "foreign key" in error_msg:
            return False, "Operation failed: Referenced record does not exist"
        elif "unique" in error_msg:
            return False, "Operation failed: Duplicate entry violates unique constraint"
        else:
            return False, f"Database integrity error: {error}"

    def get_last_row_id(self) -> Optional[int]:
        """Get the ID of the last inserted row."""
        try:
            return self.cursor.lastrowid
        except sqlite3.Error:
            return None

    def close(self) -> None:
        """Close the database connection."""
        try:
            if self.conn:
                self.conn.close()
                self.conn = None
                self.cursor = None
        except sqlite3.Error as e:
            print(f"Error closing database connection: {e}")

    # Context Manager Support
    def __enter__(self) -> "DatabaseManager":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    # Utility Methods
    def get_table_info(self, table_name: str) -> List[Tuple]:
        """Get schema information for a specific table."""
        return self._execute_safe_query(f"PRAGMA table_info({table_name})")

    def get_database_stats(self) -> dict:
        """Get basic database statistics."""
        tables = ["users", "students", "courses", "lessons", "student_progress"]
        stats = {}

        for table in tables:
            result = self._execute_safe_query(f"SELECT COUNT(*) FROM {table}")
            stats[table] = result[0][0] if result else 0

        return stats

    def backup_database(self, backup_path: str = None) -> Tuple[bool, str]:
        """Create a backup of the database."""
        try:
            if backup_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = f"sunday_school_backup_{timestamp}.db"

            # Ensure the connection is open
            if not self.conn:
                self.init_database()

            # Create backup connection
            backup_conn = sqlite3.connect(backup_path)
            self.conn.backup(backup_conn)
            backup_conn.close()

            return True, f"Backup created successfully: {backup_path}"

        except Exception as e:
            return False, f"Error creating database backup: {e}"

    def restore_database(self, backup_path: str) -> Tuple[bool, str]:
        """Restore database from a backup file."""
        try:
            if not os.path.exists(backup_path):
                return False, f"Backup file not found: {backup_path}"

            # Validate backup file
            if not self._is_valid_sqlite_database(backup_path):
                return False, "Invalid backup file: Not a valid SQLite database"

            # Close current connection and replace with backup
            self.close()
            shutil.copy2(backup_path, self.db_name)

            # Reinitialize database connection
            self.init_database()

            return True, "Database restored successfully from backup"

        except PermissionError:
            return False, "Permission error: Cannot access backup file or database"
        except Exception as e:
            return False, f"Error restoring database: {e}"

    def _is_valid_sqlite_database(self, file_path: str) -> bool:
        """Check if a file is a valid SQLite database."""
        try:
            test_conn = sqlite3.connect(file_path)
            test_conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            test_conn.close()
            return True
        except sqlite3.Error:
            return False

    def get_backup_info(self) -> dict:
        """Get information about database for backup purposes."""
        try:
            info = {
                "database_file": self.db_name,
                "database_size": os.path.getsize(self.db_name)
                if os.path.exists(self.db_name)
                else 0,
                "table_counts": self.get_database_stats(),
                "schema_version": self._get_schema_version(),
                "last_backup": None,
            }
            return info
        except Exception as e:
            print(f"Error getting backup info: {e}")
            return {}

    def _get_schema_version(self) -> int:
        """Get the database schema version."""
        try:
            version_result = self.cursor.execute("PRAGMA user_version").fetchone()
            return version_result[0] if version_result else 0
        except sqlite3.Error:
            return 0
