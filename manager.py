# manager.py
"""
Sunday School Management System Business Logic

This module provides the core business logic for the Sunday School management system,
handling operations for users, students, courses, lessons, exams, and progress tracking.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from database import DatabaseManager
from models import EthiopianDateConverter, User


class SundaySchoolManager:
    """
    Core business logic layer for Sunday School Management System.
    """

    def __init__(self) -> None:
        self.db = DatabaseManager()
        self.date_converter = EthiopianDateConverter()
        self._exam_forecaster = ExamForecaster(self)
        self._progress_tracker = ProgressTracker(self)

    # User Management Methods
    def login_user(self, username: str, password: str) -> Tuple[bool, object]:
        """Authenticate user credentials and update last login."""
        try:
            user_data = self.db.verify_user(username, password)
            if user_data:
                user_id, username, role = user_data
                self.db.update_last_login(user_id)
                return True, User(user_id, username, role)
            return False, "Invalid username or password"
        except Exception as e:
            return False, "System error during login"

    def create_user(
        self, username: str, password: str, role: str = "admin"
    ) -> Tuple[bool, str]:
        """Create a new system user."""
        return self.db.create_user(username, password, role)

    def get_all_users(self) -> List[User]:
        """Retrieve all system users."""
        try:
            users_data = self.db.get_all_users()
            return [User(*user_data) for user_data in users_data]
        except Exception:
            return []

    def delete_user(self, user_id: int) -> Tuple[bool, str]:
        """Delete a user from the system."""
        return self.db.delete_user(user_id)

    # Utility Methods
    def get_ethiopian_date(self, gregorian_date: Optional[datetime] = None) -> str:
        """Convert Gregorian date to Ethiopian date using the external converter."""
        return self.date_converter.to_ethiopian(gregorian_date)

    def get_student_statistics(self) -> Dict[str, int]:
        """Get comprehensive student statistics for analytics."""
        stats = {}

        queries = {
            "total_students": "SELECT COUNT(*) FROM students",
            "active_students": "SELECT COUNT(*) FROM students WHERE status = 'Active'",
            "total_courses": "SELECT COUNT(*) FROM courses",
            "total_lessons": "SELECT COUNT(*) FROM lessons",
        }

        for key, query in queries.items():
            result = self.db.execute_query(query)
            stats[key] = result[0][0] if result else 0

        return stats

    # Student Management Methods
    def add_student(
        self,
        name: str,
        phone: str,
        course_id: int,
        starting_lesson_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """Add a new student to the system."""
        try:
            registration_date = datetime.now().strftime("%Y-%m-%d")
            course_info = self._get_course_info(course_id)

            if not course_info:
                return False, "Course not found"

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
            return self._create_initial_progress_records(
                student_id, course_info, starting_lesson_id, registration_date
            )

        except Exception as e:
            return False, f"System error: {str(e)}"

    def _create_initial_progress_records(
        self,
        student_id: int,
        course_info: tuple,
        starting_lesson_id: int,
        registration_date: str,
    ) -> Tuple[bool, str]:
        """Create initial progress records for a new student."""
        course_id, course_name, description, course_type, lessons_per_day = course_info

        if course_type == "multiple":
            lessons_to_enroll = self._get_lessons_to_enroll_multiple(
                course_id, starting_lesson_id, lessons_per_day
            )
        else:
            lessons_to_enroll = [starting_lesson_id]

        for lesson_id in lessons_to_enroll:
            success, message = self.db.execute_update(
                "INSERT INTO student_progress (student_id, lesson_id, start_date) VALUES (?, ?, ?)",
                (student_id, lesson_id, registration_date),
            )
            if not success:
                self.db.execute_update(
                    "DELETE FROM students WHERE id = ?", (student_id,)
                )
                return False, f"Failed to create progress record: {message}"

        return (
            True,
            f"Student added successfully with {len(lessons_to_enroll)} lesson(s)",
        )

    def get_all_students(self) -> List[Tuple]:
        """Get all students with their current lesson and course information including IDs."""
        return self.db.execute_query(
            """
            SELECT s.id, s.name, s.phone, s.status,
                   l.name, c.name, s.registration_date,
                   s.current_lesson_id, s.current_course_id
            FROM students s
            LEFT JOIN lessons l ON s.current_lesson_id = l.id
            LEFT JOIN courses c ON s.current_course_id = c.id
            ORDER BY s.name
            """
        )

    def _update_student_progress_comprehensive(
        self, student_id: int, new_course_id: int, new_lesson_id: Optional[int]
    ) -> Tuple[bool, str]:
        """Comprehensive update of student progress when course or lesson changes."""
        try:
            # Get current student info
            current_info = self.db.execute_query(
                "SELECT current_course_id, current_lesson_id FROM students WHERE id = ?",
                (student_id,),
            )

            if not current_info:
                return False, "Student not found"

            old_course_id, old_lesson_id = current_info[0]

            # If course changed, delete all progress for old course
            if old_course_id != new_course_id:
                delete_success, delete_message = self.db.execute_update(
                    "DELETE FROM student_progress WHERE student_id = ? AND lesson_id IN (SELECT id FROM lessons WHERE course_id = ?)",
                    (student_id, old_course_id),
                )

                if not delete_success:
                    return False, f"Failed to clear old progress: {delete_message}"

            # If lesson changed within same course, delete progress for lessons after the new lesson
            elif old_lesson_id != new_lesson_id and new_lesson_id:
                # Get the lesson order of the new lesson
                new_lesson_order = self.db.execute_query(
                    "SELECT lesson_order FROM lessons WHERE id = ?", (new_lesson_id,)
                )

                if new_lesson_order:
                    delete_success, delete_message = self.db.execute_update(
                        """DELETE FROM student_progress
                        WHERE student_id = ? AND lesson_id IN (
                            SELECT id FROM lessons
                            WHERE course_id = ? AND lesson_order > ?
                        )""",
                        (student_id, new_course_id, new_lesson_order[0][0]),
                    )

                    if not delete_success:
                        return (
                            False,
                            f"Failed to clear subsequent progress: {delete_message}",
                        )

            # Create progress record for the new lesson if it doesn't exist
            if new_lesson_id:
                existing_progress = self.db.execute_query(
                    "SELECT id FROM student_progress WHERE student_id = ? AND lesson_id = ?",
                    (student_id, new_lesson_id),
                )

                if not existing_progress:
                    start_date = datetime.now().strftime("%Y-%m-%d")
                    success, message = self.db.execute_update(
                        "INSERT INTO student_progress (student_id, lesson_id, start_date) VALUES (?, ?, ?)",
                        (student_id, new_lesson_id, start_date),
                    )

                    if not success:
                        return False, f"Failed to create progress record: {message}"

            return True, "Student progress updated successfully"

        except Exception as e:
            return False, f"Error updating student progress: {str(e)}"

    def update_student_course_lesson(
        self,
        student_id: int,
        name: str,
        phone: str,
        course_id: int,
        lesson_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """Update student information including course and lesson."""
        try:
            # Validate the new course and lesson
            if not self._validate_course_lesson(course_id, lesson_id):
                return False, "Invalid course or lesson selection"

            # If no specific lesson provided, use the first lesson of the course
            if not lesson_id:
                first_lesson = self.db.execute_query(
                    "SELECT id FROM lessons WHERE course_id = ? ORDER BY lesson_order ASC LIMIT 1",
                    (course_id,),
                )
                lesson_id = first_lesson[0][0] if first_lesson else None

            # Update progress first
            progress_success, progress_message = (
                self._update_student_progress_comprehensive(
                    student_id, course_id, lesson_id
                )
            )

            if not progress_success:
                return False, progress_message

            # Update student basic info
            success, message = self.db.execute_update(
                "UPDATE students SET name = ?, phone = ?, current_course_id = ?, current_lesson_id = ? WHERE id = ?",
                (name, phone, course_id, lesson_id, student_id),
            )

            if not success:
                return False, message

            return True, "Student updated successfully with course and lesson changes"

        except Exception as e:
            return False, f"Error updating student: {str(e)}"

    def _validate_course_lesson(self, course_id: int, lesson_id: Optional[int]) -> bool:
        """Validate that the lesson belongs to the course."""
        if not lesson_id:
            return True  # No lesson specified is valid

        result = self.db.execute_query(
            "SELECT id FROM lessons WHERE id = ? AND course_id = ?",
            (lesson_id, course_id),
        )
        return bool(result)

    def _has_course_lesson_changed(
        self, student_id: int, new_course_id: int, new_lesson_id: Optional[int]
    ) -> bool:
        """Check if student's course or lesson has changed."""
        current_info = self.db.execute_query(
            "SELECT current_course_id, current_lesson_id FROM students WHERE id = ?",
            (student_id,),
        )

        if not current_info:
            return False

        current_course_id, current_lesson_id = current_info[0]

        return current_course_id != new_course_id or current_lesson_id != new_lesson_id

    def _update_student_progress(
        self, student_id: int, course_id: int, lesson_id: Optional[int]
    ) -> Tuple[bool, str]:
        """Update student progress when course or lesson changes."""
        try:
            # Delete existing progress records for the old course
            delete_success, delete_message = self.db.execute_update(
                "DELETE FROM student_progress WHERE student_id = ? AND lesson_id IN (SELECT id FROM lessons WHERE course_id = ?)",
                (student_id, course_id),
            )

            if not delete_success:
                return False, f"Failed to clear old progress: {delete_message}"

            # If no specific lesson provided, use the first lesson of the course
            if not lesson_id:
                first_lesson = self.db.execute_query(
                    "SELECT id FROM lessons WHERE course_id = ? ORDER BY lesson_order ASC LIMIT 1",
                    (course_id,),
                )
                lesson_id = first_lesson[0][0] if first_lesson else None

            if lesson_id:
                # Create new progress record
                start_date = datetime.now().strftime("%Y-%m-%d")
                success, message = self.db.execute_update(
                    "INSERT INTO student_progress (student_id, lesson_id, start_date) VALUES (?, ?, ?)",
                    (student_id, lesson_id, start_date),
                )

                if not success:
                    return False, f"Failed to create progress record: {message}"

            return (
                True,
                "Student course and lesson updated successfully with new progress records",
            )

        except Exception as e:
            return False, f"Error updating student progress: {str(e)}"

    def update_student(
        self, student_id: int, name: str, phone: str
    ) -> Tuple[bool, str]:
        """Update student basic information (kept for backward compatibility)."""
        # Get current course and lesson to preserve them
        current_info = self.db.execute_query(
            "SELECT current_course_id, current_lesson_id FROM students WHERE id = ?",
            (student_id,),
        )

        if not current_info:
            return False, "Student not found"

        current_course_id, current_lesson_id = current_info[0]

        return self.update_student_course_lesson(
            student_id, name, phone, current_course_id, current_lesson_id
        )

    # Course Management Methods
    def add_course(
        self,
        name: str,
        description: str,
        course_type: str = "single",
        lessons_per_day: int = 1,
    ) -> Tuple[bool, str]:
        """Add a new course to the system."""
        if course_type not in ["single", "multiple"]:
            return False, "Course type must be 'single' or 'multiple'"

        if course_type == "multiple" and (lessons_per_day < 1 or lessons_per_day > 5):
            return False, "Lessons per day must be between 1 and 5 for multiple courses"

        return self.db.execute_update(
            "INSERT INTO courses (name, description, course_type, lessons_per_day) VALUES (?, ?, ?, ?)",
            (name, description, course_type, lessons_per_day),
        )

    def get_all_courses(self) -> List[Tuple]:
        """Get all courses."""
        return self.db.execute_query(
            "SELECT id, name, description, course_type, lessons_per_day FROM courses ORDER BY name"
        )

    def delete_course(self, course_id: int) -> Tuple[bool, str]:
        """Delete a course and its associated lessons."""
        return self.db.execute_update("DELETE FROM courses WHERE id = ?", (course_id,))

    def update_course(
        self,
        course_id: int,
        name: str,
        description: str,
        course_type: str = "single",
        lessons_per_day: int = 1,
    ) -> Tuple[bool, str]:
        """Update course information."""
        if course_type not in ["single", "multiple"]:
            return False, "Course type must be 'single' or 'multiple'"

        if course_type == "multiple" and (lessons_per_day < 2 or lessons_per_day > 5):
            return False, "Lessons per day must be between 2 and 5 for multiple courses"

        return self.db.execute_update(
            "UPDATE courses SET name = ?, description = ?, course_type = ?, lessons_per_day = ? WHERE id = ?",
            (name, description, course_type, lessons_per_day, course_id),
        )

    # Lesson Management Methods
    def add_lesson(
        self, course_id: int, name: str, days_required: int, lesson_order: int
    ) -> Tuple[bool, str]:
        """Add a new lesson to a course."""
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
            "INSERT INTO lessons (course_id, name, days_required, lesson_order) VALUES (?, ?, ?, ?)",
            (course_id, name, days_required, lesson_order),
        )

        return (
            (True, f"Lesson '{name}' added successfully")
            if success
            else (False, message)
        )

    def get_all_lessons(self) -> List[Tuple]:
        """Get all lessons with course names."""
        return self.db.execute_query(
            """
            SELECT l.id, c.name, l.name, l.days_required, l.lesson_order
            FROM lessons l
            JOIN courses c ON l.course_id = c.id
            ORDER BY c.name, l.lesson_order
            """
        )

    def get_lessons_by_course(self, course_id: int) -> List[Tuple]:
        """Get all lessons for a specific course."""
        return self.db.execute_query(
            "SELECT id, name, days_required, lesson_order FROM lessons WHERE course_id = ? ORDER BY lesson_order",
            (course_id,),
        )

    def delete_lesson(self, lesson_id: int) -> Tuple[bool, str]:
        """Delete a lesson."""
        # Check if any students are currently on this lesson
        result = self.db.execute_query(
            "SELECT COUNT(*) FROM students WHERE current_lesson_id = ?", (lesson_id,)
        )

        if result and result[0][0] > 0:
            return False, "Cannot delete lesson that has enrolled students"

        return self.db.execute_update("DELETE FROM lessons WHERE id = ?", (lesson_id,))

    def update_lesson(
        self,
        lesson_id: int,
        name: str,
        days_required: int,
        lesson_order: int,
        course_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """Update lesson information."""
        # Check course type constraints
        validation_error = self._validate_lesson_update(
            lesson_id, days_required, course_id
        )
        if validation_error:
            return False, validation_error

        # Check for duplicate lesson order
        if self._is_duplicate_lesson_order(lesson_id, lesson_order, course_id):
            return False, f"Lesson order {lesson_order} already exists for this course"

        return self._perform_lesson_update(
            lesson_id, name, days_required, lesson_order, course_id
        )

    # Date Calculation Methods
    def compute_lesson_schedule(
        self, start_date: object, days_required: int
    ) -> datetime:
        """Compute lesson completion date considering only Monday-Saturday classes."""
        try:
            if isinstance(start_date, str):
                start_date = datetime.strptime(start_date, "%Y-%m-%d")

            current_date = start_date
            class_days_completed = 0

            while class_days_completed < days_required:
                if current_date.weekday() != 6:  # Skip Sundays
                    class_days_completed += 1

                if class_days_completed < days_required:
                    current_date += timedelta(days=1)

            return current_date
        except Exception as e:
            raise ValueError(f"Error computing lesson schedule: {e}")

    def get_next_class_day(self, from_date: object) -> datetime:
        """Get the next class day (Monday-Saturday) from given date."""
        try:
            if isinstance(from_date, str):
                from_date = datetime.strptime(from_date, "%Y-%m-%d")

            next_day = from_date + timedelta(days=1)
            while next_day.weekday() == 6:  # Skip Sundays
                next_day += timedelta(days=1)
            return next_day
        except Exception as e:
            raise ValueError(f"Error getting next class day: {e}")

    def get_next_saturday(self, from_date: Optional[object] = None) -> datetime:
        """Get the next Saturday from given date (or from today if not provided)."""
        try:
            if from_date is None:
                from_date = datetime.now()
            elif isinstance(from_date, str):
                from_date = datetime.strptime(from_date, "%Y-%m-%d")

            days_until_saturday = (5 - from_date.weekday() + 7) % 7
            if days_until_saturday == 0:
                days_until_saturday = 7  # If today is Saturday, get next Saturday
            return from_date + timedelta(days=days_until_saturday)
        except Exception as e:
            raise ValueError(f"Error getting next Saturday: {e}")

    # Exam Forecasting Methods (delegated to ExamForecaster)
    def get_students_for_upcoming_exam(self) -> List[Dict]:
        """Get students eligible for exams on the upcoming Saturday."""
        next_saturday = self.get_next_saturday()
        return self._exam_forecaster.get_students_for_exam_date(next_saturday)

    def get_students_for_next_saturday(self) -> List[Dict]:
        """Get students eligible for exams on the Saturday after the upcoming one."""
        next_saturday = self.get_next_saturday()
        following_saturday = self.get_next_saturday(next_saturday + timedelta(days=1))
        return self._exam_forecaster.get_students_for_exam_date(following_saturday)

    # Progress Tracking Methods (delegated to ProgressTracker)
    def get_student_progress_details(self, student_id: int) -> Optional[Dict]:
        """Get detailed progress information for a student."""
        return self._progress_tracker.get_student_progress_details(student_id)

    def get_student_progress_forecast(
        self, student_id: int, weeks_ahead: int = 4
    ) -> List[Dict]:
        """Forecast student progress for the specified number of weeks ahead."""
        return self._progress_tracker.get_student_progress_forecast(
            student_id, weeks_ahead
        )

    def reset_student_lesson(self, student_id: int, lesson_id: int) -> Tuple[bool, str]:
        """Reset a student's progress to a specific lesson."""
        return self._progress_tracker.reset_student_lesson(student_id, lesson_id)

    def get_student_lesson_history(self, student_id: int) -> List[Dict]:
        """Get complete lesson history for a student."""
        return self._progress_tracker.get_student_lesson_history(student_id)

    def get_student_performance_stats(self, student_id: int) -> Dict:
        """Get performance statistics for a student."""
        return self._progress_tracker.get_student_performance_stats(student_id)

    # Helper Methods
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

    def _get_lessons_to_enroll_multiple(
        self, course_id: int, starting_lesson_id: int, lessons_per_day: int
    ) -> List[int]:
        """Get the list of lessons to enroll a student in for multiple lesson courses."""
        lessons = self.db.execute_query(
            """
            SELECT id, lesson_order
            FROM lessons
            WHERE course_id = ? AND lesson_order >= (
                SELECT lesson_order FROM lessons WHERE id = ?
            )
            ORDER BY lesson_order
            LIMIT ?
            """,
            (course_id, starting_lesson_id, lessons_per_day),
        )
        return [lesson[0] for lesson in lessons]

    def _validate_lesson_update(
        self, lesson_id: int, days_required: int, course_id: Optional[int]
    ) -> Optional[str]:
        """Validate lesson update constraints."""
        if course_id:
            course_info = self.db.execute_query(
                "SELECT course_type FROM courses WHERE id = ?", (course_id,)
            )
        else:
            course_info = self.db.execute_query(
                "SELECT course_id FROM lessons WHERE id = ?", (lesson_id,)
            )
            if course_info:
                course_id = course_info[0][0]
                course_info = self.db.execute_query(
                    "SELECT course_type FROM courses WHERE id = ?", (course_id,)
                )

        if course_info and course_info[0][0] == "multiple" and days_required != 1:
            return "Multiple lesson courses must have days_required = 1"

        return None

    def _is_duplicate_lesson_order(
        self, lesson_id: int, lesson_order: int, course_id: Optional[int]
    ) -> bool:
        """Check if lesson order already exists."""
        if course_id:
            result = self.db.execute_query(
                "SELECT id FROM lessons WHERE course_id = ? AND lesson_order = ? AND id != ?",
                (course_id, lesson_order, lesson_id),
            )
        else:
            result = self.db.execute_query(
                "SELECT id FROM lessons WHERE lesson_order = ? AND id != ?",
                (lesson_order, lesson_id),
            )
        return bool(result)

    def _perform_lesson_update(
        self,
        lesson_id: int,
        name: str,
        days_required: int,
        lesson_order: int,
        course_id: Optional[int],
    ) -> Tuple[bool, str]:
        """Perform the actual lesson update in database."""
        if course_id:
            return self.db.execute_update(
                "UPDATE lessons SET name = ?, days_required = ?, lesson_order = ?, course_id = ? WHERE id = ?",
                (name, days_required, lesson_order, course_id, lesson_id),
            )
        else:
            return self.db.execute_update(
                "UPDATE lessons SET name = ?, days_required = ?, lesson_order = ? WHERE id = ?",
                (name, days_required, lesson_order, lesson_id),
            )

    def get_system_notifications(self) -> List[Dict]:
        """Get system notifications for failures and skips."""
        notifications = []

        try:
            # Check for students with 3+ failures on same lesson
            failure_notifications = self.db.execute_query("""
                SELECT s.id, s.name, l.name, COUNT(*) as failure_count
                FROM student_progress sp
                JOIN students s ON sp.student_id = s.id
                JOIN lessons l ON sp.lesson_id = l.id
                WHERE sp.exam_result = 'Fail' AND s.status = 'Active'
                GROUP BY sp.student_id, sp.lesson_id
                HAVING failure_count >= 3
            """)

            for student_id, student_name, lesson_name, count in failure_notifications:
                notifications.append(
                    {
                        "type": "failure",
                        "message": f"Student {student_name} has failed lesson '{lesson_name}' {count} times",
                        "student_name": student_name,
                        "lesson_name": lesson_name,
                        "count": count,
                        "student_id": student_id,
                    }
                )

            # Check for students with multiple exam skips
            skip_notifications = self.db.execute_query("""
                SELECT s.id, s.name, COUNT(*) as skip_count
                FROM student_progress sp
                JOIN students s ON sp.student_id = s.id
                WHERE sp.exam_result = 'Not Taken' AND sp.exam_date IS NOT NULL AND s.status = 'Active'
                GROUP BY sp.student_id
                HAVING skip_count >= 3
            """)

            for student_id, student_name, count in skip_notifications:
                notifications.append(
                    {
                        "type": "skip",
                        "message": f"Student {student_name} has skipped {count} exams",
                        "student_name": student_name,
                        "count": count,
                        "student_id": student_id,
                    }
                )

        except Exception as e:
            print(f"Error getting notifications: {e}")

        return notifications

    def mark_student_dropout(
        self, student_id: int, reason: str = "Poor performance"
    ) -> Tuple[bool, str]:
        """Mark a student as dropped out."""
        return self.db.execute_update(
            "UPDATE students SET status = 'Dropped Out' WHERE id = ?", (student_id,)
        )


class ExamForecaster:
    """Handles exam forecasting logic for students."""

    def __init__(self, manager: SundaySchoolManager):
        self.manager = manager
        self.db = manager.db

    def get_students_for_exam_date(self, exam_date: object) -> List[Dict]:
        """Get students eligible for exam on specific date."""
        try:
            if isinstance(exam_date, str):
                exam_date = datetime.strptime(exam_date, "%Y-%m-%d")

            eligible_students = []
            active_students = self.db.execute_query("""
                SELECT s.id, s.name, s.phone, s.current_course_id, c.course_type
                FROM students s
                JOIN courses c ON s.current_course_id = c.id
                WHERE s.status = 'Active'
            """)

            for student in active_students:
                student_id, name, phone, course_id, course_type = student

                if course_type == "multiple":
                    student_exams = self._get_multiple_course_exams(
                        student_id, course_id, exam_date
                    )
                else:
                    student_exams = self._get_single_course_exams(
                        student_id, course_id, exam_date
                    )

                eligible_students.extend(student_exams)

            return eligible_students

        except Exception:
            return []

    def _get_single_course_exams(
        self, student_id: int, course_id: int, target_exam_date: datetime
    ) -> List[Dict]:
        """Forecast exam lessons for single course students."""
        student_info = self.db.execute_query(
            """
            SELECT s.current_lesson_id, sp.start_date, l.lesson_order
            FROM students s
            JOIN student_progress sp ON s.id = sp.student_id AND s.current_lesson_id = sp.lesson_id
            JOIN lessons l ON s.current_lesson_id = l.id
            WHERE s.id = ? AND sp.exam_result IS NULL
            """,
            (student_id,),
        )

        if not student_info:
            return []

        current_lesson_id, current_start_date, current_order = student_info[0]
        all_lessons = self.db.execute_query(
            "SELECT id, name, days_required, lesson_order FROM lessons WHERE course_id = ? AND lesson_order >= ? ORDER BY lesson_order",
            (course_id, current_order),
        )

        if not all_lessons:
            return []

        return self._forecast_lessons(
            student_id,
            course_id,
            all_lessons,
            current_start_date,
            target_exam_date,
            "single",
        )

    def _get_multiple_course_exams(
        self, student_id: int, course_id: int, target_exam_date: datetime
    ) -> List[Dict]:
        """Forecast exam lessons for multiple course students."""
        course_info = self.db.execute_query(
            "SELECT lessons_per_day FROM courses WHERE id = ?", (course_id,)
        )
        if not course_info:
            return []

        lessons_per_day = course_info[0][0]
        student_info = self.db.execute_query(
            """
            SELECT MIN(sp.start_date) as earliest_start, MIN(l.lesson_order) as start_order
            FROM student_progress sp
            JOIN lessons l ON sp.lesson_id = l.id
            WHERE sp.student_id = ? AND l.course_id = ? AND sp.exam_result IS NULL
            """,
            (student_id, course_id),
        )

        if not student_info or not student_info[0][0]:
            return []

        earliest_start_date, start_order = student_info[0]
        all_lessons = self.db.execute_query(
            "SELECT id, name, days_required, lesson_order FROM lessons WHERE course_id = ? AND lesson_order >= ? ORDER BY lesson_order",
            (course_id, start_order),
        )

        if not all_lessons:
            return []

        return self._forecast_lessons(
            student_id,
            course_id,
            all_lessons,
            earliest_start_date,
            target_exam_date,
            "multiple",
            lessons_per_day,
        )

    def _forecast_lessons(
        self,
        student_id: int,
        course_id: int,
        all_lessons: List,
        start_date: str,
        target_exam_date: datetime,
        course_type: str,
        lessons_per_day: int = 1,
    ) -> List[Dict]:
        """Forecast lessons for exam date prediction."""
        exam_lessons = []
        current_date = datetime.strptime(start_date, "%Y-%m-%d")

        if course_type == "multiple":
            lesson_groups = self._group_lessons(all_lessons, lessons_per_day)
            for group in lesson_groups:
                finish_date = self.manager.compute_lesson_schedule(current_date, 1)
                exam_date = self._calculate_exam_date(finish_date)

                if exam_date.date() == target_exam_date.date():
                    exam_lessons.extend(
                        self._create_exam_entries(
                            student_id, course_id, group, exam_date, current_date
                        )
                    )

                current_date = self.manager.get_next_class_day(finish_date)
                if exam_date.date() > target_exam_date.date():
                    break
        else:
            for lesson in all_lessons:
                lesson_id, lesson_name, days_required, lesson_order = lesson
                finish_date = self.manager.compute_lesson_schedule(
                    current_date, days_required
                )
                exam_date = self._calculate_exam_date(finish_date)

                if exam_date.date() == target_exam_date.date():
                    exam_lessons.append(
                        self._create_exam_entry(
                            student_id,
                            course_id,
                            lesson_id,
                            lesson_name,
                            exam_date,
                            current_date,
                            finish_date,
                        )
                    )

                current_date = self.manager.get_next_class_day(finish_date)
                if exam_date.date() > target_exam_date.date():
                    break

        return exam_lessons

    def _group_lessons(self, lessons: List, lessons_per_day: int) -> List[List]:
        """Group lessons for multiple course type."""
        groups = []
        current_group = []

        for lesson in lessons:
            current_group.append(
                {
                    "lesson_id": lesson[0],
                    "name": lesson[1],
                    "days_required": lesson[2],
                    "lesson_order": lesson[3],
                }
            )

            if len(current_group) >= lessons_per_day:
                groups.append(current_group)
                current_group = []

        if current_group:
            groups.append(current_group)

        return groups

    def _calculate_exam_date(self, finish_date: datetime) -> datetime:
        """Calculate exam date from lesson finish date."""
        if finish_date.weekday() == 5:  # If finishes on Saturday
            return self.manager.get_next_saturday(finish_date + timedelta(days=1))
        else:
            return self.manager.get_next_saturday(finish_date)

    def _create_exam_entry(
        self,
        student_id: int,
        course_id: int,
        lesson_id: int,
        lesson_name: str,
        exam_date: datetime,
        start_date: datetime,
        finish_date: datetime,
    ) -> Dict:
        """Create an exam entry dictionary."""
        return {
            "student_id": student_id,
            "name": self._get_student_name(student_id),
            "phone": self._get_student_phone(student_id),
            "lesson_id": lesson_id,
            "lesson_name": lesson_name,
            "course_name": self._get_course_name(course_id),
            "exam_date": exam_date,
            "start_date": start_date.strftime("%Y-%m-%d"),
            "finish_date": finish_date,
        }

    def _create_exam_entries(
        self,
        student_id: int,
        course_id: int,
        lesson_group: List,
        exam_date: datetime,
        start_date: datetime,
    ) -> List[Dict]:
        """Create multiple exam entries for a lesson group."""
        entries = []
        for lesson in lesson_group:
            entries.append(
                self._create_exam_entry(
                    student_id,
                    course_id,
                    lesson["lesson_id"],
                    lesson["name"],
                    exam_date,
                    start_date,
                    exam_date,  # finish_date same as exam_date for multiple courses
                )
            )
        return entries

    def _get_student_name(self, student_id: int) -> str:
        result = self.db.execute_query(
            "SELECT name FROM students WHERE id = ?", (student_id,)
        )
        return result[0][0] if result else "Unknown Student"

    def _get_student_phone(self, student_id: int) -> str:
        result = self.db.execute_query(
            "SELECT phone FROM students WHERE id = ?", (student_id,)
        )
        return result[0][0] if result else ""

    def _get_course_name(self, course_id: int) -> str:
        result = self.db.execute_query(
            "SELECT name FROM courses WHERE id = ?", (course_id,)
        )
        return result[0][0] if result else "Unknown Course"


class ProgressTracker:
    """Handles student progress tracking and statistics."""

    def __init__(self, manager: SundaySchoolManager):
        self.manager = manager
        self.db = manager.db

    def get_student_progress_details(self, student_id: int) -> Optional[Dict]:
        """Get detailed progress information for a student."""
        try:
            # Get student basic info
            student_info = self.db.execute_query(
                """
                SELECT s.name, s.phone, s.status, s.registration_date,
                       c.name, c.course_type, c.lessons_per_day,
                       l.name as current_lesson_name, l.lesson_order as current_lesson_order,
                       l.days_required as current_days_required
                FROM students s
                JOIN courses c ON s.current_course_id = c.id
                LEFT JOIN lessons l ON s.current_lesson_id = l.id
                WHERE s.id = ?
            """,
                (student_id,),
            )

            if not student_info:
                return None

            (
                name,
                phone,
                status,
                reg_date,
                course_name,
                course_type,
                lessons_per_day,
                curr_lesson_name,
                curr_lesson_order,
                curr_days_req,
            ) = student_info[0]

            # Get current progress record
            current_progress = self.db.execute_query(
                """
                SELECT start_date, exam_date, exam_result
                FROM student_progress
                WHERE student_id = ? AND lesson_id = (
                    SELECT current_lesson_id FROM students WHERE id = ?
                )
            """,
                (student_id, student_id),
            )

            # Calculate failure count for current lesson
            failure_count = self.db.execute_query(
                """
                SELECT COUNT(*) FROM student_progress
                WHERE student_id = ? AND lesson_id = (
                    SELECT current_lesson_id FROM students WHERE id = ?
                ) AND exam_result = 'Fail'
            """,
                (student_id, student_id),
            )

            # Calculate total skip count for student
            skip_count = self.db.execute_query(
                """
                SELECT COUNT(*) FROM student_progress
                WHERE student_id = ? AND exam_result = 'Not Taken' AND exam_date IS NOT NULL
            """,
                (student_id,),
            )

            # Calculate finish date for current lesson
            finish_date = None
            if current_progress and current_progress[0][0]:  # if start_date exists
                start_date = datetime.strptime(current_progress[0][0], "%Y-%m-%d")
                if course_type == "single" and curr_days_req:
                    finish_date = self.manager.compute_lesson_schedule(
                        start_date, curr_days_req
                    )
                else:
                    finish_date = start_date  # Multiple courses finish same day

            # Calculate exam date
            exam_date = None
            if finish_date:
                if finish_date.weekday() == 5:  # Saturday
                    exam_date = self.manager.get_next_saturday(
                        finish_date + timedelta(days=1)
                    )
                else:
                    exam_date = self.manager.get_next_saturday(finish_date)

            student_data = {
                "student_info": {
                    "name": name,
                    "phone": phone,
                    "status": status,
                    "registration_date": reg_date,
                    "course_name": course_name,
                    "course_type": course_type,
                    "lessons_per_day": lessons_per_day,
                },
                "current_lesson": {
                    "name": curr_lesson_name,
                    "lesson_order": curr_lesson_order,
                    "days_required": curr_days_req,
                    "start_date": current_progress[0][0] if current_progress else None,
                    "finish_date": finish_date,
                    "exam_date": exam_date,
                    "exam_result": current_progress[0][2] if current_progress else None,
                    "failure_count": failure_count[0][0] if failure_count else 0,
                    "skip_count": skip_count[0][0] if skip_count else 0,
                },
            }

            return student_data

        except Exception as e:
            print(f"Error getting student progress details: {e}")
            return None

    def get_student_progress_forecast(
        self, student_id: int, weeks_ahead: int = 4
    ) -> List[Dict]:
        """Forecast student progress for the specified number of weeks ahead."""
        try:
            forecast = []

            # Get student current info
            student_info = self.db.execute_query(
                """
                SELECT s.current_course_id, s.current_lesson_id, c.course_type, c.lessons_per_day
                FROM students s
                JOIN courses c ON s.current_course_id = c.id
                WHERE s.id = ?
            """,
                (student_id,),
            )

            if not student_info:
                return forecast

            course_id, current_lesson_id, course_type, lessons_per_day = student_info[0]

            # Get current lesson info
            current_lesson = self.db.execute_query(
                """
                SELECT name, lesson_order, days_required FROM lessons WHERE id = ?
            """,
                (current_lesson_id,),
            )

            if not current_lesson:
                return forecast

            current_lesson_name, current_order, current_days = current_lesson[0]

            # Get all remaining lessons
            remaining_lessons = self.db.execute_query(
                """
                SELECT id, name, lesson_order, days_required
                FROM lessons
                WHERE course_id = ? AND lesson_order >= ?
                ORDER BY lesson_order
            """,
                (course_id, current_order),
            )

            if not remaining_lessons:
                return forecast

            # Calculate start date (use current date for forecast)
            current_date = datetime.now()

            if course_type == "single":
                # Single course forecast
                for lesson in remaining_lessons:
                    lesson_id, lesson_name, lesson_order, days_required = lesson

                    # Calculate finish date
                    finish_date = self.manager.compute_lesson_schedule(
                        current_date, days_required
                    )
                    exam_date = self.manager.get_next_saturday(finish_date)

                    forecast.append(
                        {
                            "lesson_id": lesson_id,
                            "lesson_name": lesson_name,
                            "lesson_order": lesson_order,
                            "start_date": current_date,
                            "exam_date": exam_date,
                            "type": "current"
                            if lesson_order == current_order
                            else "future",
                        }
                    )

                    # Move to next lesson
                    current_date = self.manager.get_next_class_day(finish_date)

                    # Stop if we've forecasted enough weeks
                    weeks_covered = (exam_date - datetime.now()).days // 7
                    if weeks_covered >= weeks_ahead:
                        break
            else:
                # Multiple course forecast
                lesson_groups = []
                current_group = []

                for lesson in remaining_lessons:
                    current_group.append(
                        {
                            "lesson_id": lesson[0],
                            "lesson_name": lesson[1],
                            "lesson_order": lesson[2],
                        }
                    )

                    if len(current_group) >= lessons_per_day:
                        lesson_groups.append(current_group)
                        current_group = []

                if current_group:
                    lesson_groups.append(current_group)

                for group in lesson_groups:
                    finish_date = self.manager.compute_lesson_schedule(current_date, 1)
                    exam_date = self.manager.get_next_saturday(finish_date)

                    for lesson in group:
                        forecast.append(
                            {
                                "lesson_id": lesson["lesson_id"],
                                "lesson_name": lesson["lesson_name"],
                                "lesson_order": lesson["lesson_order"],
                                "start_date": current_date,
                                "exam_date": exam_date,
                                "type": "current"
                                if lesson["lesson_order"] == current_order
                                else "future",
                            }
                        )

                    current_date = self.manager.get_next_class_day(finish_date)

                    # Stop if we've forecasted enough weeks
                    weeks_covered = (exam_date - datetime.now()).days // 7
                    if weeks_covered >= weeks_ahead:
                        break

            return forecast

        except Exception as e:
            print(f"Error getting student progress forecast: {e}")
            return []

    def get_student_lesson_history(self, student_id: int) -> List[Dict]:
        """Get complete lesson history for a student."""
        try:
            history = self.db.execute_query(
                """
                SELECT l.name, c.name, sp.start_date, sp.exam_date, sp.exam_result, l.lesson_order
                FROM student_progress sp
                JOIN lessons l ON sp.lesson_id = l.id
                JOIN courses c ON l.course_id = c.id
                WHERE sp.student_id = ?
                ORDER BY l.lesson_order
            """,
                (student_id,),
            )

            lesson_history = []
            for (
                lesson_name,
                course_name,
                start_date,
                exam_date,
                exam_result,
                lesson_order,
            ) in history:
                eth_start = (
                    self.manager.get_ethiopian_date(start_date) if start_date else "N/A"
                )
                eth_exam = (
                    self.manager.get_ethiopian_date(exam_date) if exam_date else "N/A"
                )

                lesson_history.append(
                    {
                        "lesson_name": lesson_name,
                        "course_name": course_name,
                        "start_date": start_date,
                        "exam_date": exam_date,
                        "exam_result": exam_result or "In Progress",
                        "lesson_order": lesson_order,
                        "ethiopian_start_date": eth_start,
                        "ethiopian_exam_date": eth_exam,
                    }
                )

            return lesson_history

        except Exception as e:
            print(f"Error getting student lesson history: {e}")
            return []

    def get_student_performance_stats(self, student_id: int) -> Dict:
        """Get performance statistics for a student."""
        try:
            # Get total lessons attempted
            total_lessons = self.db.execute_query(
                """
                SELECT COUNT(*) FROM student_progress WHERE student_id = ?
            """,
                (student_id,),
            )

            # Get passed lessons
            passed_lessons = self.db.execute_query(
                """
                SELECT COUNT(*) FROM student_progress
                WHERE student_id = ? AND exam_result = 'Pass'
            """,
                (student_id,),
            )

            # Get failed lessons
            failed_lessons = self.db.execute_query(
                """
                SELECT COUNT(*) FROM student_progress
                WHERE student_id = ? AND exam_result = 'Fail'
            """,
                (student_id,),
            )

            # Calculate current streak (consecutive passes)
            streak_result = self.db.execute_query(
                """
                SELECT exam_result FROM student_progress
                WHERE student_id = ? AND exam_result IS NOT NULL
                ORDER BY exam_date DESC
            """,
                (student_id,),
            )

            current_streak = 0
            for result in streak_result:
                if result[0] == "Pass":
                    current_streak += 1
                else:
                    break

            return {
                "total_lessons": total_lessons[0][0] if total_lessons else 0,
                "passed_lessons": passed_lessons[0][0] if passed_lessons else 0,
                "failed_lessons": failed_lessons[0][0] if failed_lessons else 0,
                "current_streak": current_streak,
                "completion_rate": (passed_lessons[0][0] / total_lessons[0][0] * 100)
                if total_lessons and total_lessons[0][0] > 0
                else 0,
            }

        except Exception as e:
            print(f"Error getting student performance stats: {e}")
            return {
                "total_lessons": 0,
                "passed_lessons": 0,
                "failed_lessons": 0,
                "current_streak": 0,
                "completion_rate": 0,
            }

    def reset_student_lesson(self, student_id: int, lesson_id: int) -> Tuple[bool, str]:
        """Reset a student's progress to a specific lesson."""
        try:
            # Verify the lesson exists and get its course
            lesson_info = self.db.execute_query(
                """
                SELECT course_id FROM lessons WHERE id = ?
            """,
                (lesson_id,),
            )

            if not lesson_info:
                return False, "Lesson not found"

            course_id = lesson_info[0][0]

            # Update student's current lesson and course
            success, message = self.db.execute_update(
                """
                UPDATE students
                SET current_lesson_id = ?, current_course_id = ?
                WHERE id = ?
            """,
                (lesson_id, course_id, student_id),
            )

            if not success:
                return False, message

            # Delete progress records for lessons after the reset point
            delete_success, delete_message = self.db.execute_update(
                """
                DELETE FROM student_progress
                WHERE student_id = ? AND lesson_id IN (
                    SELECT id FROM lessons
                    WHERE course_id = ? AND lesson_order > (
                        SELECT lesson_order FROM lessons WHERE id = ?
                    )
                )
            """,
                (student_id, course_id, lesson_id),
            )

            if not delete_success:
                return False, delete_message

            # Update start date for the reset lesson to upcoming Monday
            upcoming_monday = self._get_upcoming_monday()
            update_success, update_message = self.db.execute_update(
                """
                UPDATE student_progress
                SET start_date = ?, exam_date = NULL, exam_result = NULL
                WHERE student_id = ? AND lesson_id = ?
            """,
                (upcoming_monday.strftime("%Y-%m-%d"), student_id, lesson_id),
            )

            if not update_success:
                # If no progress record exists, create one
                create_success, create_message = self.db.execute_update(
                    """
                    INSERT INTO student_progress (student_id, lesson_id, start_date)
                    VALUES (?, ?, ?)
                """,
                    (student_id, lesson_id, upcoming_monday.strftime("%Y-%m-%d")),
                )

                if not create_success:
                    return False, create_message

            return (
                True,
                f"Student progress reset to lesson successfully. New start date: {upcoming_monday.strftime('%Y-%m-%d')}",
            )

        except Exception as e:
            return False, f"Error resetting student lesson: {str(e)}"

    def _get_upcoming_monday(self) -> datetime:
        """Get the date of the upcoming Monday."""
        today = datetime.now()
        days_until_monday = (0 - today.weekday() + 7) % 7
        if days_until_monday == 0:
            days_until_monday = 7  # If today is Monday, get next Monday
        return today + timedelta(days=days_until_monday)
