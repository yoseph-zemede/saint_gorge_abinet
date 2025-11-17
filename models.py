# models.py
"""
Data Models and Ethiopian Date Converter for Sunday School System
"""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional

# Import the Ethiopian date converter - assume it's available
from ethiopian_date.converter import EthiopianDateConverter


class BaseModel:
    """Base class with common model functionality."""

    def to_dict(self) -> Dict[str, Any]:
        """Convert instance to dictionary."""
        return {
            key: value
            for key, value in self.__dict__.items()
            if not key.startswith("_")
        }

    def __repr__(self) -> str:
        """Default string representation."""
        class_name = self.__class__.__name__
        attrs = ", ".join(f"{key}={value!r}" for key, value in self.to_dict().items())
        return f"{class_name}({attrs})"


class User(BaseModel):
    """
    Represents a system user with authentication and role-based access.
    """

    def __init__(
        self,
        id: Optional[int] = None,
        username: str = "",
        role: str = "admin",
        created_date: Optional[str] = None,
        last_login: Optional[str] = None,
    ) -> None:
        self.id = id
        self.username = username
        self.role = role
        self.created_date = created_date
        self.last_login = last_login

    def __str__(self) -> str:
        return f"User {self.username} ({self.role})"


class Student(BaseModel):
    """
    Represents a Sunday School student with progress tracking.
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
        self.id = id
        self.name = name
        self.phone = phone
        self.registration_date = registration_date or datetime.now().strftime(
            "%Y-%m-%d"
        )
        self.status = status
        self.current_lesson_id = current_lesson_id
        self.current_course_id = current_course_id

    def is_active(self) -> bool:
        """Check if student is currently active."""
        return self.status == "Active"

    def __str__(self) -> str:
        return f"Student: {self.name} ({self.status})"


class Course(BaseModel):
    """
    Represents a Sunday School course containing multiple lessons.
    """

    def __init__(
        self,
        id: Optional[int] = None,
        name: str = "",
        description: str = "",
        course_type: str = "single",
        lessons_per_day: int = 1,
    ) -> None:
        self.id = id
        self.name = name
        self.description = description
        self.course_type = course_type
        self.lessons_per_day = lessons_per_day

    def is_multi_lesson_course(self) -> bool:
        """Check if this is a multi-lesson course."""
        return self.course_type == "multiple"

    def __str__(self) -> str:
        lesson_type = (
            "Single"
            if self.course_type == "single"
            else f"Multiple ({self.lessons_per_day}/day)"
        )
        return f"Course: {self.name} ({lesson_type})"


class Lesson(BaseModel):
    """
    Represents a lesson within a course with scheduling requirements.
    """

    def __init__(
        self,
        id: Optional[int] = None,
        course_id: Optional[int] = None,
        name: str = "",
        days_required: int = 3,
        lesson_order: int = 1,
    ) -> None:
        self.id = id
        self.course_id = course_id
        self.name = name
        self.days_required = days_required
        self.lesson_order = lesson_order

    def get_expected_duration(self) -> timedelta:
        """Get expected duration as timedelta."""
        return timedelta(days=self.days_required)

    def __str__(self) -> str:
        return f"Lesson: {self.name} (Order: {self.lesson_order})"


class StudentProgress(BaseModel):
    """
    Tracks student progress through lessons and exam results.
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
        self.id = id
        self.student_id = student_id
        self.lesson_id = lesson_id
        self.start_date = start_date
        self.exam_date = exam_date
        self.exam_result = exam_result

    def has_passed(self) -> bool:
        """Check if student passed the exam for this lesson."""
        return self.exam_result == "Pass"

    def has_taken_exam(self) -> bool:
        """Check if student has taken the exam."""
        return self.exam_result is not None and self.exam_result != "Not Taken"

    def get_days_to_complete(self) -> Optional[int]:
        """Calculate days taken to complete the lesson."""
        if self.start_date and self.exam_date:
            try:
                start = datetime.strptime(self.start_date, "%Y-%m-%d")
                exam = datetime.strptime(self.exam_date, "%Y-%m-%d")
                return (exam - start).days
            except ValueError:
                return None
        return None

    def __str__(self) -> str:
        result = self.exam_result or "Not Taken"
        return f"Progress: Student {self.student_id}, Lesson {self.lesson_id}, Result: {result}"


# Constants for validation
VALID_EXAM_RESULTS = {"Pass", "Fail", "Not Taken"}
VALID_USER_ROLES = {"admin", "manager"}
VALID_STUDENT_STATUSES = {"Active", "Dropped Out", "Completed"}
VALID_COURSE_TYPES = {"single", "multiple"}
