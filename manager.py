# manager.py
"""
Sunday School Management System Business Logic

This module provides the core business logic for the Sunday School management system,
handling operations for users, students, courses, lessons, exams, and progress tracking.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

from database import DatabaseManager
from models import (
    Course,
    EthiopianDateConverter,
    Lesson,
    Student,
    StudentProgress,
    User,
)

# Configure logging
logger = logging.getLogger(__name__)


class SundaySchoolManager:
    """
    Core business logic layer for Sunday School Management System.

    This class orchestrates all operations between the UI and database layers,
    providing business logic for user management, student tracking, course
    administration, lesson planning, exam scheduling, and progress monitoring.

    Attributes:
        db (DatabaseManager): Database access layer
        date_converter (EthiopianDateConverter): Date conversion utility
    """

    def __init__(self) -> None:
        """Initialize the manager with database and date converter."""
        self.db = DatabaseManager()
        self.date_converter = EthiopianDateConverter()

    # User Management Methods
    def login_user(self, username: str, password: str) -> Tuple[bool, Union[User, str]]:
        """
        Authenticate user credentials and update last login.

        Args:
            username: User's username
            password: User's password

        Returns:
            Tuple of (success: bool, result: User object or error message)
        """
        try:
            user_data = self.db.verify_user(username, password)
            if user_data:
                user_id, username, role = user_data
                self.db.update_last_login(user_id)
                return True, User(user_id, username, role)
            return False, "Invalid username or password"
        except Exception as e:
            logger.error(f"Login error for user {username}: {e}")
            return False, "System error during login"

    def create_user(
        self, username: str, password: str, role: str = "admin"
    ) -> Tuple[bool, str]:
        """
        Create a new system user.

        Args:
            username: Unique username
            password: User password
            role: User role ('admin' or 'manager')

        Returns:
            Tuple of (success: bool, message: str)
        """
        return self.db.create_user(username, password, role)

    def get_all_users(self) -> List[User]:
        """
        Retrieve all system users.

        Returns:
            List of User objects
        """
        try:
            users_data = self.db.get_all_users()
            return [User(*user_data) for user_data in users_data]
        except Exception as e:
            logger.error(f"Error retrieving users: {e}")
            return []

    def delete_user(self, user_id: int) -> Tuple[bool, str]:
        """
        Delete a user from the system.

        Args:
            user_id: ID of the user to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        return self.db.delete_user(user_id)

    # Utility Methods
    def get_ethiopian_date(
        self, gregorian_date: Optional[Union[datetime, str]] = None
    ) -> str:
        """
        Convert Gregorian date to Ethiopian date.

        Args:
            gregorian_date: Gregorian date to convert, uses current date if None

        Returns:
            Ethiopian date string in format "DD/MM/YYYY"
        """
        return self.date_converter.to_ethiopian(gregorian_date)

    def get_student_statistics(self) -> Dict[str, int]:
        """
        Get comprehensive student statistics for analytics.

        Returns:
            Dictionary containing various statistics
        """
        stats = {}

        # Total students
        result = self.db.execute_query("SELECT COUNT(*) FROM students")
        stats["total_students"] = result[0][0] if result else 0

        # Active students
        result = self.db.execute_query(
            "SELECT COUNT(*) FROM students WHERE status = 'Active'"
        )
        stats["active_students"] = result[0][0] if result else 0

        # Total courses
        result = self.db.execute_query("SELECT COUNT(*) FROM courses")
        stats["total_courses"] = result[0][0] if result else 0

        # Total lessons
        result = self.db.execute_query("SELECT COUNT(*) FROM lessons")
        stats["total_lessons"] = result[0][0] if result else 0

        return stats

    # Placeholder methods for future implementation
    def compute_lesson_schedule(
        self, start_date: Union[datetime, str], days_required: int
    ) -> datetime:
        """
        Compute lesson completion date considering only Monday-Saturday classes.

        Args:
            start_date: Lesson start date as datetime or string (YYYY-MM-DD)
            days_required: Number of class days required to complete the lesson

        Returns:
            Calculated completion date as datetime
        """
        # This will be implemented in Phase 4
        pass

    def get_next_saturday(
        self, from_date: Optional[Union[datetime, str]] = None
    ) -> datetime:
        """
        Get the next Saturday from given date (or from today if not provided).

        Args:
            from_date: Starting date as datetime, string, or None for current date

        Returns:
            Next Saturday as datetime
        """
        # This will be implemented in Phase 4
        pass
