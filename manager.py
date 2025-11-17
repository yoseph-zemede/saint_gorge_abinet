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

    # Student Management Methods
    def add_student(
        self,
        name: str,
        phone: str,
        course_id: int,
        starting_lesson_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """
        Add a new student to the system.

        Args:
            name: Student's full name
            phone: Contact phone number
            course_id: ID of the course to enroll in
            starting_lesson_id: Optional starting lesson ID, uses first lesson if not provided

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            registration_date = datetime.now().strftime("%Y-%m-%d")

            # Get course info
            course_info = self._get_course_info(course_id)
            if not course_info:
                return False, "Course not found"

            course_id, course_name, description, course_type, lessons_per_day = (
                course_info
            )

            # Validate starting lesson
            starting_lesson_id = self._validate_starting_lesson(
                course_id, starting_lesson_id
            )
            if not starting_lesson_id:
                return False, "Invalid starting lesson"

            # Insert student
            success, message = self.db.execute_update(
                """
                INSERT INTO students (name, phone, registration_date, current_lesson_id, current_course_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, phone, registration_date, starting_lesson_id, course_id),
            )

            if not success:
                return False, message

            student_id = self.db.get_last_row_id()

            # Add initial progress record
            success, message = self.db.execute_update(
                """
                INSERT INTO student_progress (student_id, lesson_id, start_date)
                VALUES (?, ?, ?)
                """,
                (student_id, starting_lesson_id, registration_date),
            )

            if success:
                return True, f"Student '{name}' added successfully"
            else:
                # Rollback student creation if progress record fails
                self.db.execute_update(
                    "DELETE FROM students WHERE id = ?", (student_id,)
                )
                return False, f"Failed to create progress record: {message}"

        except Exception as e:
            logger.error(f"Error adding student {name}: {e}")
            return False, f"System error: {str(e)}"

    def _get_course_info(self, course_id: int) -> Optional[Tuple]:
        """Get course information including course_type and lessons_per_day."""
        result = self.db.execute_query(
            "SELECT id, name, description, course_type, lessons_per_day FROM courses WHERE id = ?",
            (course_id,),
        )
        return result[0] if result else None

    def _validate_starting_lesson(
        self, course_id: int, starting_lesson_id: Optional[int]
    ) -> Optional[int]:
        """Validate and get the appropriate starting lesson ID."""
        if not starting_lesson_id:
            # Get first lesson of the course
            result = self.db.execute_query(
                "SELECT id FROM lessons WHERE course_id = ? ORDER BY lesson_order ASC LIMIT 1",
                (course_id,),
            )
            return result[0][0] if result else None
        else:
            # Verify the starting lesson belongs to the selected course
            result = self.db.execute_query(
                "SELECT id FROM lessons WHERE id = ? AND course_id = ?",
                (starting_lesson_id, course_id),
            )
            return starting_lesson_id if result else None

    def get_all_students(self) -> List[Tuple]:
        """
        Get all students with their current lesson and course information.

        Returns:
            List of tuples containing student information
        """
        return self.db.execute_query(
            """
            SELECT s.id, s.name, s.phone, s.status, l.name, c.name, s.registration_date
            FROM students s
            LEFT JOIN lessons l ON s.current_lesson_id = l.id
            LEFT JOIN courses c ON s.current_course_id = c.id
            ORDER BY s.name
            """
        )

    def update_student(
        self, student_id: int, name: str, phone: str
    ) -> Tuple[bool, str]:
        """
        Update student information.

        Args:
            student_id: ID of the student to update
            name: New student name
            phone: New phone number

        Returns:
            Tuple of (success: bool, message: str)
        """
        success, message = self.db.execute_update(
            "UPDATE students SET name = ?, phone = ? WHERE id = ?",
            (name, phone, student_id),
        )
        return success, message

    def dropout_student(self, student_id: int) -> Tuple[bool, str]:
        """
        Mark student as dropped out.

        Args:
            student_id: ID of the student to mark as dropped out

        Returns:
            Tuple of (success: bool, message: str)
        """
        success, message = self.db.execute_update(
            "UPDATE students SET status = 'Dropped Out' WHERE id = ?",
            (student_id,),
        )
        return success, message

    # Course Management Methods
    def add_course(
        self,
        name: str,
        description: str,
        course_type: str = "single",
        lessons_per_day: int = 1,
    ) -> Tuple[bool, str]:
        """
        Add a new course to the system.

        Args:
            name: Course name
            description: Course description
            course_type: 'single' or 'multiple'
            lessons_per_day: Number of lessons per day (only for multiple type)

        Returns:
            Tuple of (success: bool, message: str)
        """
        if course_type not in ["single", "multiple"]:
            return False, "Course type must be 'single' or 'multiple'"

        if course_type == "multiple" and (lessons_per_day < 1 or lessons_per_day > 5):
            return False, "Lessons per day must be between 1 and 5 for multiple courses"

        success, message = self.db.execute_update(
            "INSERT INTO courses (name, description, course_type, lessons_per_day) VALUES (?, ?, ?, ?)",
            (name, description, course_type, lessons_per_day),
        )
        return success, message

    def get_all_courses(self) -> List[Tuple]:
        """
        Get all courses.

        Returns:
            List of tuples containing course information
        """
        return self.db.execute_query(
            "SELECT id, name, description, course_type, lessons_per_day FROM courses ORDER BY name"
        )

    def delete_course(self, course_id: int) -> Tuple[bool, str]:
        """
        Delete a course and its associated lessons.

        Args:
            course_id: ID of the course to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        success, message = self.db.execute_update(
            "DELETE FROM courses WHERE id = ?", (course_id,)
        )
        return success, message

    def update_course(
        self,
        course_id: int,
        name: str,
        description: str,
        course_type: str = "single",
        lessons_per_day: int = 1,
    ) -> Tuple[bool, str]:
        """
        Update course information.

        Args:
            course_id: ID of the course to update
            name: New course name
            description: New course description
            course_type: 'single' or 'multiple'
            lessons_per_day: Number of lessons per day (only for multiple type)

        Returns:
            Tuple of (success: bool, message: str)
        """
        if course_type not in ["single", "multiple"]:
            return False, "Course type must be 'single' or 'multiple'"

        if course_type == "multiple" and (lessons_per_day < 2 or lessons_per_day > 5):
            return False, "Lessons per day must be between 2 and 5 for multiple courses"

        success, message = self.db.execute_update(
            "UPDATE courses SET name = ?, description = ?, course_type = ?, lessons_per_day = ? WHERE id = ?",
            (name, description, course_type, lessons_per_day, course_id),
        )
        return success, message

    # Lesson Management Methods
    def add_lesson(
        self, course_id: int, name: str, days_required: int, lesson_order: int
    ) -> Tuple[bool, str]:
        """
        Add a new lesson to a course.

        Args:
            course_id: ID of the parent course
            name: Lesson name
            days_required: Number of days required to complete
            lesson_order: Order of lesson in the course sequence

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Check if course is multiple type and enforce days_required = 1
        course_info = self.db.execute_query(
            "SELECT course_type FROM courses WHERE id = ?", (course_id,)
        )
        if course_info and course_info[0][0] == "multiple" and days_required != 1:
            return False, "Multiple lesson courses must have days_required = 1"

        # Check if lesson order already exists
        result = self.db.execute_query(
            "SELECT id FROM lessons WHERE course_id = ? AND lesson_order = ?",
            (course_id, lesson_order),
        )

        if result:
            return False, f"Lesson order {lesson_order} already exists for this course"

        success, message = self.db.execute_update(
            """
            INSERT INTO lessons (course_id, name, days_required, lesson_order)
            VALUES (?, ?, ?, ?)
            """,
            (course_id, name, days_required, lesson_order),
        )

        if success:
            return True, f"Lesson '{name}' added successfully"
        else:
            return False, message

    def get_all_lessons(self) -> List[Tuple]:
        """
        Get all lessons with course names.

        Returns:
            List of tuples containing lesson information
        """
        return self.db.execute_query(
            """
            SELECT l.id, c.name, l.name, l.days_required, l.lesson_order
            FROM lessons l
            JOIN courses c ON l.course_id = c.id
            ORDER BY c.name, l.lesson_order
            """
        )

    def get_lessons_by_course(self, course_id: int) -> List[Tuple]:
        """
        Get all lessons for a specific course.

        Args:
            course_id: ID of the course

        Returns:
            List of tuples containing lesson information
        """
        return self.db.execute_query(
            """
            SELECT id, name, days_required, lesson_order
            FROM lessons
            WHERE course_id = ?
            ORDER BY lesson_order
            """,
            (course_id,),
        )

    def delete_lesson(self, lesson_id: int) -> Tuple[bool, str]:
        """
        Delete a lesson.

        Args:
            lesson_id: ID of the lesson to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Check if any students are currently on this lesson
        result = self.db.execute_query(
            "SELECT COUNT(*) FROM students WHERE current_lesson_id = ?",
            (lesson_id,),
        )

        if result and result[0][0] > 0:
            return False, "Cannot delete lesson that has enrolled students"

        success, message = self.db.execute_update(
            "DELETE FROM lessons WHERE id = ?", (lesson_id,)
        )
        return success, message

    def update_lesson(
        self,
        lesson_id: int,
        name: str,
        days_required: int,
        lesson_order: int,
        course_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """
        Update lesson information.

        Args:
            lesson_id: ID of the lesson to update
            name: New lesson name
            days_required: New days required
            lesson_order: New lesson order
            course_id: Optional new course ID

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Check if course is multiple type and enforce days_required = 1
        if course_id:
            course_info = self.db.execute_query(
                "SELECT course_type FROM courses WHERE id = ?", (course_id,)
            )
            if course_info and course_info[0][0] == "multiple" and days_required != 1:
                return False, "Multiple lesson courses must have days_required = 1"
        else:
            # Get current course
            course_info = self.db.execute_query(
                "SELECT course_id FROM lessons WHERE id = ?", (lesson_id,)
            )
            if course_info:
                course_id = course_info[0][0]
                course_type_info = self.db.execute_query(
                    "SELECT course_type FROM courses WHERE id = ?", (course_id,)
                )
                if (
                    course_type_info
                    and course_type_info[0][0] == "multiple"
                    and days_required != 1
                ):
                    return False, "Multiple lesson courses must have days_required = 1"

        if course_id:
            # Check if lesson order already exists for this course (excluding current lesson)
            result = self.db.execute_query(
                """
                SELECT id FROM lessons WHERE course_id = ? AND lesson_order = ? AND id != ?
                """,
                (course_id, lesson_order, lesson_id),
            )

            if result:
                return (
                    False,
                    f"Lesson order {lesson_order} already exists for this course",
                )

        if course_id:
            success, message = self.db.execute_update(
                """
                UPDATE lessons SET name = ?, days_required = ?, lesson_order = ?, course_id = ?
                WHERE id = ?
                """,
                (name, days_required, lesson_order, course_id, lesson_id),
            )
        else:
            success, message = self.db.execute_update(
                """
                UPDATE lessons SET name = ?, days_required = ?, lesson_order = ?
                WHERE id = ?
                """,
                (name, days_required, lesson_order, lesson_id),
            )

        return success, message
