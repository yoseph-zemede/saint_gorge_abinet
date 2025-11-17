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
import sqlite3
from typing import Any, Dict, List, Optional, Tuple, Union


class DatabaseManager:
    """
    Manages SQLite database operations for the Sunday School Management System.

    This class provides a comprehensive interface for all database operations
    including user management, student tracking, course administration, and
    progress monitoring.

    Attributes:
        db_name (str): Name of the SQLite database file
        conn (sqlite3.Connection): Database connection object
        cursor (sqlite3.Cursor): Database cursor for executing queries
    """

    def __init__(self, db_name: str = "sunday_school.db") -> None:
        """
        Initialize the DatabaseManager with database connection.

        Args:
            db_name: Name of the SQLite database file. Defaults to "sunday_school.db".
        """
        self.db_name = db_name
        self.conn: Optional[sqlite3.Connection] = None
        self.cursor: Optional[sqlite3.Cursor] = None
        self.init_database()

    def init_database(self) -> None:
        """
        Initialize SQLite database connection and create required tables.

        This method:
        1. Establishes database connection
        2. Enables foreign key constraints
        3. Creates all necessary tables
        4. Creates default admin user if no users exist

        Raises:
            sqlite3.Error: If database initialization fails
        """
        try:
            self.conn = sqlite3.connect(self.db_name, check_same_thread=False)
            self.cursor = self.conn.cursor()

            # Enable foreign keys for referential integrity
            self.cursor.execute("PRAGMA foreign_keys = ON")

            self._create_tables()
            self._create_default_admin()

        except sqlite3.Error as e:
            raise sqlite3.Error(f"Database initialization failed: {e}")

    def _create_tables(self) -> None:
        """
        Create all required database tables if they don't exist.
        """
        table_definitions = [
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
            # Courses table for course management - ADD course_type
            """
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                course_type TEXT DEFAULT 'single',  -- 'single' or 'multiple'
                lessons_per_day INTEGER DEFAULT 1   -- Only for multiple type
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

        for table_sql in table_definitions:
            try:
                self.cursor.execute(table_sql)
            except sqlite3.Error as e:
                print(f"Error creating table: {e}")
                raise

        self.conn.commit()

    def _create_default_admin(self) -> None:
        """
        Create default admin user if no users exist in the database.

        Creates a default admin user with:
        - Username: 'admin'
        - Password: 'admin123'
        - Role: 'admin'

        Note: In production, the default password should be changed immediately.
        """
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
        """
        Hash a password using SHA-256 algorithm.

        Args:
            password: Plain text password to hash

        Returns:
            SHA-256 hash of the password as hexadecimal string

        Note: For production use, consider using more secure hashing algorithms
              like bcrypt or Argon2 with salt.
        """
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_user(self, username: str, password: str) -> Optional[Tuple]:
        """
        Verify user credentials against the database.

        Args:
            username: Username to verify
            password: Password to verify

        Returns:
            Tuple containing (user_id, username, role) if credentials are valid,
            None otherwise
        """
        try:
            password_hash = self._hash_password(password)
            self.cursor.execute(
                "SELECT id, username, role FROM users WHERE username = ? AND password_hash = ?",
                (username, password_hash),
            )
            return self.cursor.fetchone()
        except sqlite3.Error as e:
            print(f"Error verifying user: {e}")
            return None

    def update_last_login(self, user_id: int) -> bool:
        """
        Update the last login timestamp for a user.

        Args:
            user_id: ID of the user to update

        Returns:
            True if update was successful, False otherwise
        """
        try:
            self.cursor.execute(
                "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
                (user_id,),
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Error updating last login: {e}")
            return False

    def create_user(
        self, username: str, password: str, role: str = "admin"
    ) -> Tuple[bool, str]:
        """
        Create a new user in the database.

        Args:
            username: Unique username for the new user
            password: Password for the new user
            role: User role ('admin' or 'manager'). Defaults to 'admin'

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Validate input parameters
            if not username or not password:
                return False, "Username and password are required"

            if len(password) < 6:
                return False, "Password must be at least 6 characters long"

            if role not in ["admin", "manager"]:
                return False, "Role must be either 'admin' or 'manager'"

            password_hash = self._hash_password(password)
            self.cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, password_hash, role),
            )
            self.conn.commit()
            return True, "User created successfully"

        except sqlite3.IntegrityError:
            return False, "Username already exists"
        except sqlite3.Error as e:
            return False, f"Database error creating user: {str(e)}"
        except Exception as e:
            return False, f"Unexpected error creating user: {str(e)}"

    def get_all_users(self) -> List[Tuple]:
        """
        Retrieve all users from the database.

        Returns:
            List of tuples containing user information:
            (id, username, role, created_date, last_login)
        """
        try:
            return self.cursor.execute(
                "SELECT id, username, role, created_date, last_login FROM users ORDER BY created_date DESC"
            ).fetchall()
        except sqlite3.Error as e:
            print(f"Error retrieving users: {e}")
            return []

    def delete_user(self, user_id: int) -> Tuple[bool, str]:
        """
        Delete a user from the database.

        Prevents deletion of the last admin user to maintain system accessibility.

        Args:
            user_id: ID of the user to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Check if this is the last admin
            admin_count = self.cursor.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'admin'"
            ).fetchone()[0]

            user_role_result = self.cursor.execute(
                "SELECT role FROM users WHERE id = ?", (user_id,)
            ).fetchone()

            if not user_role_result:
                return False, "User not found"

            user_role = user_role_result[0]

            # Prevent deletion of last admin user
            if user_role == "admin" and admin_count <= 1:
                return False, "Cannot delete the last admin user"

            # Execute deletion
            self.cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            self.conn.commit()

            # Verify deletion was successful
            if self.cursor.rowcount > 0:
                return True, "User deleted successfully"
            else:
                return False, "User not found or could not be deleted"

        except sqlite3.Error as e:
            return False, f"Database error deleting user: {str(e)}"

    # Generic Database Operations
    def execute_query(self, query: str, params: Tuple = ()) -> List[Tuple]:
        """
        Execute a SELECT query and return results.

        Args:
            query: SQL SELECT query string
            params: Parameters for the query

        Returns:
            List of tuples containing query results

        Raises:
            sqlite3.Error: If query execution fails
        """
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except sqlite3.Error as e:
            print(f"Query execution error: {e}")
            raise

    def execute_update(self, query: str, params: Tuple = ()) -> Tuple[bool, str]:
        """
        Execute an UPDATE, INSERT, or DELETE query.

        Args:
            query: SQL UPDATE/INSERT/DELETE query string
            params: Parameters for the query

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            self.cursor.execute(query, params)
            self.conn.commit()

            # Check if any rows were affected
            if self.cursor.rowcount > 0:
                return True, "Operation completed successfully"
            else:
                return True, "Operation completed but no rows were affected"

        except sqlite3.IntegrityError as e:
            error_msg = str(e).lower()
            if "foreign key" in error_msg:
                return False, "Operation failed: Referenced record does not exist"
            elif "unique" in error_msg:
                return (
                    False,
                    "Operation failed: Duplicate entry violates unique constraint",
                )
            else:
                return False, f"Database integrity error: {e}"
        except sqlite3.Error as e:
            return False, f"Database error: {e}"

    def get_last_row_id(self) -> Optional[int]:
        """
        Get the ID of the last inserted row.

        Returns:
            ID of the last inserted row, or None if no insertion has occurred
        """
        try:
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Error getting last row ID: {e}")
            return None

    def close(self) -> None:
        """
        Close the database connection.

        This should be called when the DatabaseManager is no longer needed
        to ensure proper cleanup of database resources.
        """
        try:
            if self.conn:
                self.conn.close()
                self.conn = None
                self.cursor = None
        except sqlite3.Error as e:
            print(f"Error closing database connection: {e}")

    # Context Manager Support
    def __enter__(self) -> "DatabaseManager":
        """
        Support for context manager protocol.

        Returns:
            DatabaseManager instance
        """
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """
        Clean up database connection when exiting context.

        Args:
            exc_type: Exception type if an exception occurred
            exc_val: Exception value if an exception occurred
            exc_tb: Exception traceback if an exception occurred
        """
        self.close()

    # Additional Utility Methods
    def get_table_info(self, table_name: str) -> List[Tuple]:
        """
        Get schema information for a specific table.

        Args:
            table_name: Name of the table to inspect

        Returns:
            List of tuples containing column information
        """
        try:
            return self.cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
        except sqlite3.Error as e:
            print(f"Error getting table info for {table_name}: {e}")
            return []

    def get_database_stats(self) -> Dict[str, int]:
        """
        Get basic database statistics.

        Returns:
            Dictionary containing counts of records in main tables
        """
        stats = {}
        tables = ["users", "students", "courses", "lessons", "student_progress"]

        for table in tables:
            try:
                count = self.cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[
                    0
                ]
                stats[table] = count
            except sqlite3.Error as e:
                print(f"Error counting records in {table}: {e}")
                stats[table] = 0

        return stats

    def backup_database(self, backup_path: str = None) -> Tuple[bool, str]:
        """
        Create a backup of the database.

        Args:
            backup_path: Path where the backup should be saved. If None, generates automatic name.

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            if backup_path is None:
                # Generate automatic backup filename with timestamp
                from datetime import datetime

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

        except sqlite3.Error as e:
            return False, f"Error creating database backup: {e}"
        except Exception as e:
            return False, f"Unexpected error during backup: {e}"

    def restore_database(self, backup_path: str) -> Tuple[bool, str]:
        """
        Restore database from a backup file.

        Args:
            backup_path: Path to the backup file

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Validate backup file exists and is a valid SQLite database
            if not os.path.exists(backup_path):
                return False, f"Backup file not found: {backup_path}"

            # Test if the backup file is a valid SQLite database
            try:
                test_conn = sqlite3.connect(backup_path)
                test_conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
                test_conn.close()
            except sqlite3.Error:
                return False, "Invalid backup file: Not a valid SQLite database"

            # Close current connection
            self.close()

            # Replace current database with backup
            import shutil

            shutil.copy2(backup_path, self.db_name)

            # Reinitialize database connection
            self.init_database()

            return True, "Database restored successfully from backup"

        except PermissionError:
            return False, "Permission error: Cannot access backup file or database"
        except Exception as e:
            return False, f"Error restoring database: {e}"

    def get_backup_info(self) -> Dict[str, Any]:
        """
        Get information about database for backup purposes.

        Returns:
            Dictionary with database information
        """
        try:
            info = {}

            # Basic database info
            info["database_file"] = self.db_name
            info["database_size"] = (
                os.path.getsize(self.db_name) if os.path.exists(self.db_name) else 0
            )

            # Table counts
            info["table_counts"] = self.get_database_stats()

            # Schema version (if you add one in the future)
            try:
                version_result = self.cursor.execute("PRAGMA user_version").fetchone()
                info["schema_version"] = version_result[0] if version_result else 0
            except:
                info["schema_version"] = 0

            # Last backup time (you could store this in a settings table)
            info["last_backup"] = None

            return info

        except Exception as e:
            print(f"Error getting backup info: {e}")
            return {}
