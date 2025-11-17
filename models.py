# models.py
"""
Data Models and Ethiopian Date Converter for Sunday School System

This module provides:
- Ethiopian date conversion functionality with fallback handling
- Data models for all core entities in the Sunday School management system
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple, Union

# Configure logging
logger = logging.getLogger(__name__)

# Import your custom Ethiopian date converter
try:
    from ethiopian_date.converter import EthiopianDateConverter

    ETHIOPIAN_CALENDAR_AVAILABLE = True
    logger.info("Custom Ethiopian date converter successfully imported")
except ImportError as e:
    ETHIOPIAN_CALENDAR_AVAILABLE = False
    logger.warning(f"Ethiopian date converter not available: {e}")
    print(f"Ethiopian date converter not available: {e}")


class User:
    """
    Represents a system user with authentication and role-based access.

    Attributes:
        id: Unique identifier for the user
        username: User's login username
        role: User role ('admin' or 'manager')
        created_date: Date when the user account was created
        last_login: Date of the user's last login
    """

    def __init__(
        self,
        id: Optional[int] = None,
        username: str = "",
        role: str = "admin",
        created_date: Optional[str] = None,
        last_login: Optional[str] = None,
    ) -> None:
        """
        Initialize a User instance.

        Args:
            id: User ID. If None, will be set by database
            username: Unique username for login
            role: User role, defaults to 'admin'
            created_date: Account creation date in 'YYYY-MM-DD' format
            last_login: Last login date in 'YYYY-MM-DD HH:MM:SS' format
        """
        self.id = id
        self.username = username
        self.role = role
        self.created_date = created_date
        self.last_login = last_login

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert User instance to dictionary.

        Returns:
            Dictionary representation of the user
        """
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "created_date": self.created_date,
            "last_login": self.last_login,
        }

    def __repr__(self) -> str:
        """String representation of User instance."""
        return f"User(id={self.id}, username='{self.username}', role='{self.role}')"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"User {self.username} ({self.role})"


class Student:
    """
    Represents a Sunday School student with progress tracking.

    Attributes:
        id: Unique identifier for the student
        name: Student's full name
        phone: Contact phone number
        registration_date: Date when student registered
        status: Current status ('Active', 'Dropped Out', 'Completed')
        current_lesson_id: ID of the current lesson the student is studying
        current_course_id: ID of the current course the student is enrolled in
    """

    def __init__(
        self,
        id: Optional[int] = None,
        name: str = "",
        phone: str = "",
        registration_date: Optional[str] = None,
        status: str = "Active",
        current_lesson_id: Optional[int] = None,
        current_course_id: Optional[int] = None,
    ) -> None:
        """
        Initialize a Student instance.

        Args:
            id: Student ID. If None, will be set by database
            name: Student's full name
            phone: Contact phone number
            registration_date: Registration date in 'YYYY-MM-DD' format.
                             Defaults to current date if None
            status: Student status, defaults to 'Active'
            current_lesson_id: ID of current lesson
            current_course_id: ID of current course
        """
        self.id = id
        self.name = name
        self.phone = phone
        self.registration_date = registration_date or datetime.now().strftime(
            "%Y-%m-%d"
        )
        self.status = status
        self.current_lesson_id = current_lesson_id
        self.current_course_id = current_course_id

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Student instance to dictionary.

        Returns:
            Dictionary representation of the student
        """
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "registration_date": self.registration_date,
            "status": self.status,
            "current_lesson_id": self.current_lesson_id,
            "current_course_id": self.current_course_id,
        }

    def is_active(self) -> bool:
        """
        Check if student is currently active.

        Returns:
            True if student status is 'Active', False otherwise
        """
        return self.status == "Active"

    def __repr__(self) -> str:
        """String representation of Student instance."""
        return f"Student(id={self.id}, name='{self.name}', status='{self.status}')"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"Student: {self.name} ({self.status})"


class Course:
    """
    Represents a Sunday School course containing multiple lessons.

    Attributes:
        id: Unique identifier for the course
        name: Course name
        description: Course description and details
        course_type: 'single' or 'multiple'
        lessons_per_day: Number of lessons per day (only for multiple type)
    """

    def __init__(
        self,
        id: Optional[int] = None,
        name: str = "",
        description: str = "",
        course_type: str = "single",
        lessons_per_day: int = 1,
    ) -> None:
        """
        Initialize a Course instance.

        Args:
            id: Course ID. If None, will be set by database
            name: Course name
            description: Course description
            course_type: 'single' or 'multiple'
            lessons_per_day: Number of lessons per day (only for multiple type)
        """
        self.id = id
        self.name = name
        self.description = description
        self.course_type = course_type
        self.lessons_per_day = lessons_per_day

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Course instance to dictionary.

        Returns:
            Dictionary representation of the course
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "course_type": self.course_type,
            "lessons_per_day": self.lessons_per_day,
        }

    def is_multi_lesson_course(self) -> bool:
        """
        Check if this is a multi-lesson course.

        Returns:
            True if multiple lessons per day allowed, False if single lesson
        """
        return self.course_type == "multiple"

    def __repr__(self) -> str:
        """String representation of Course instance."""
        return f"Course(id={self.id}, name='{self.name}', type='{self.course_type}', lessons_per_day={self.lessons_per_day})"

    def __str__(self) -> str:
        """Human-readable string representation."""
        lesson_type = (
            "Single"
            if self.course_type == "single"
            else f"Multiple ({self.lessons_per_day}/day)"
        )
        return f"Course: {self.name} ({lesson_type})"


class Lesson:
    """
    Represents a lesson within a course with scheduling requirements.

    Attributes:
        id: Unique identifier for the lesson
        course_id: ID of the parent course
        name: Lesson name
        days_required: Number of days required to complete the lesson
        lesson_order: Order of the lesson within the course
    """

    def __init__(
        self,
        id: Optional[int] = None,
        course_id: Optional[int] = None,
        name: str = "",
        days_required: int = 3,
        lesson_order: int = 1,
    ) -> None:
        """
        Initialize a Lesson instance.

        Args:
            id: Lesson ID. If None, will be set by database
            course_id: ID of the parent course
            name: Lesson name
            days_required: Days required to complete, defaults to 3
            lesson_order: Order in course sequence, defaults to 1
        """
        self.id = id
        self.course_id = course_id
        self.name = name
        self.days_required = days_required
        self.lesson_order = lesson_order

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert Lesson instance to dictionary.

        Returns:
            Dictionary representation of the lesson
        """
        return {
            "id": self.id,
            "course_id": self.course_id,
            "name": self.name,
            "days_required": self.days_required,
            "lesson_order": self.lesson_order,
        }

    def get_expected_duration(self) -> timedelta:
        """
        Get expected duration as timedelta.

        Returns:
            timedelta representing the expected duration in days
        """
        return timedelta(days=self.days_required)

    def __repr__(self) -> str:
        """String representation of Lesson instance."""
        return f"Lesson(id={self.id}, name='{self.name}', order={self.lesson_order})"

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"Lesson: {self.name} (Order: {self.lesson_order})"


class StudentProgress:
    """
    Tracks student progress through lessons and exam results.

    Attributes:
        id: Unique identifier for the progress record
        student_id: ID of the student
        lesson_id: ID of the lesson
        start_date: Date when the student started the lesson
        exam_date: Date when the exam was taken
        exam_result: Result of the exam ('Pass', 'Fail', 'Not Taken')
    """

    def __init__(
        self,
        id: Optional[int] = None,
        student_id: Optional[int] = None,
        lesson_id: Optional[int] = None,
        start_date: Optional[str] = None,
        exam_date: Optional[str] = None,
        exam_result: Optional[str] = None,
    ) -> None:
        """
        Initialize a StudentProgress instance.

        Args:
            id: Progress record ID. If None, will be set by database
            student_id: ID of the student
            lesson_id: ID of the lesson
            start_date: Lesson start date in 'YYYY-MM-DD' format
            exam_date: Exam date in 'YYYY-MM-DD' format
            exam_result: Exam result
        """
        self.id = id
        self.student_id = student_id
        self.lesson_id = lesson_id
        self.start_date = start_date
        self.exam_date = exam_date
        self.exam_result = exam_result

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert StudentProgress instance to dictionary.

        Returns:
            Dictionary representation of the progress record
        """
        return {
            "id": self.id,
            "student_id": self.student_id,
            "lesson_id": self.lesson_id,
            "start_date": self.start_date,
            "exam_date": self.exam_date,
            "exam_result": self.exam_result,
        }

    def has_passed(self) -> bool:
        """
        Check if student passed the exam for this lesson.

        Returns:
            True if exam_result is 'Pass', False otherwise
        """
        return self.exam_result == "Pass"

    def has_taken_exam(self) -> bool:
        """
        Check if student has taken the exam.

        Returns:
            True if exam_result is not None and not 'Not Taken', False otherwise
        """
        return self.exam_result is not None and self.exam_result != "Not Taken"

    def get_days_to_complete(self) -> Optional[int]:
        """
        Calculate days taken to complete the lesson.

        Returns:
            Number of days from start_date to exam_date, or None if dates are missing
        """
        if self.start_date and self.exam_date:
            try:
                start = datetime.strptime(self.start_date, "%Y-%m-%d")
                exam = datetime.strptime(self.exam_date, "%Y-%m-%d")
                return (exam - start).days
            except ValueError:
                return None
        return None

    def __repr__(self) -> str:
        """String representation of StudentProgress instance."""
        return f"StudentProgress(id={self.id}, student_id={self.student_id}, lesson_id={self.lesson_id})"

    def __str__(self) -> str:
        """Human-readable string representation."""
        result = self.exam_result or "Not Taken"
        return f"Progress: Student {self.student_id}, Lesson {self.lesson_id}, Result: {result}"


# Utility functions for working with data models
def create_student_from_dict(data: Dict[str, Any]) -> Student:
    """
    Create a Student instance from a dictionary.

    Args:
        data: Dictionary containing student data

    Returns:
        Student instance

    Raises:
        KeyError: If required fields are missing
    """
    required_fields = ["name"]
    for field in required_fields:
        if field not in data:
            raise KeyError(f"Missing required field: {field}")

    return Student(
        id=data.get("id"),
        name=data["name"],
        phone=data.get("phone", ""),
        registration_date=data.get("registration_date"),
        status=data.get("status", "Active"),
        current_lesson_id=data.get("current_lesson_id"),
        current_course_id=data.get("current_course_id"),
    )


def create_course_from_dict(data: Dict[str, Any]) -> Course:
    """
    Create a Course instance from a dictionary.

    Args:
        data: Dictionary containing course data

    Returns:
        Course instance

    Raises:
        KeyError: If required fields are missing
    """
    if "name" not in data:
        raise KeyError("Missing required field: name")

    return Course(
        id=data.get("id"),
        name=data["name"],
        description=data.get("description", ""),
    )


def validate_exam_result(result: str) -> bool:
    """
    Validate if an exam result is valid.

    Args:
        result: Exam result to validate

    Returns:
        True if result is valid, False otherwise
    """
    valid_results = ["Pass", "Fail", "Not Taken", None]
    return result in valid_results
