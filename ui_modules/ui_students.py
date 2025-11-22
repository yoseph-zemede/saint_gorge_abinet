# ui_students.py
"""
Student management UI components for Sunday School Management System
"""

from typing import List, Optional, Tuple

import pandas as pd
import streamlit as st

from .ui_common import BaseUI, FormComponentsMixin


class StudentsUI(BaseUI, FormComponentsMixin):
    """Student management functionality."""

    def render_students_management(self) -> None:
        """Render students management section."""
        self.render_section_header("👨‍🎓 Students Management")

        tab1, tab2, tab3, tab4 = st.tabs(
            ["Add Student", "View Students", "Edit Student", "Student Actions"]
        )

        with tab1:
            self._render_add_student_tab()
        with tab2:
            self._render_view_students_tab()
        with tab3:
            self._render_edit_student_tab()
        with tab4:
            self._render_student_actions_tab()

    def _render_add_student_tab(self) -> None:
        """Render add student form."""
        st.subheader("Add New Student")

        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input("Student Name", key="add_student_name")
            phone = st.text_input("Phone Number", key="add_student_phone")

        with col2:
            course_id, starting_lesson_id = self.render_course_selection("add")

        if st.button("Add Student", type="primary", key="add_student_button"):
            if name and course_id:
                success, message = self.manager.add_student(
                    name, phone, course_id, starting_lesson_id
                )
                if success:
                    st.success(message)
                else:
                    st.error(message)
            else:
                st.error("Please fill all required fields")

    def _render_view_students_tab(self) -> None:
        """Render table displaying all students."""
        st.subheader("All Students")
        students = self.manager.get_all_students()

        if students:
            students_data = []
            for student in students:
                # Unpack all 9 columns
                (
                    id,
                    name,
                    phone,
                    status,
                    current_lesson_name,
                    course_name,
                    reg_date,
                    current_lesson_id,
                    current_course_id,
                ) = student

                # Convert registration date to Ethiopian
                eth_reg_date = (
                    self.manager.get_ethiopian_date(reg_date) if reg_date else "N/A"
                )

                students_data.append(
                    {
                        "ID": id,
                        "Name": name,
                        "Phone": phone,
                        "Status": status,
                        "Current Lesson": current_lesson_name or "Not Started",
                        "Course": course_name or "Not Enrolled",
                        "Registration Date": f"{reg_date} (Eth: {eth_reg_date})"
                        if reg_date
                        else "N/A",
                    }
                )

            students_df = pd.DataFrame(students_data)
            st.dataframe(
                students_df, use_container_width=True, key="view_students_table"
            )

            # Add summary statistics
            self._render_student_summary_stats(students)
        else:
            st.info("No students found")

    def _render_student_summary_stats(self, students: List[Tuple]) -> None:
        """Render student summary statistics."""
        st.subheader("📊 Student Summary")

        total_students = len(students)
        active_students = len([s for s in students if s[3] == "Active"])
        dropped_students = len([s for s in students if s[3] == "Dropped Out"])

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Students", total_students)
        with col2:
            st.metric("Active Students", active_students)
        with col3:
            st.metric("Dropped Out", dropped_students)
        with col4:
            active_rate = (
                (active_students / total_students * 100) if total_students > 0 else 0
            )
            st.metric("Active Rate", f"{active_rate:.1f}%")

    def _render_edit_student_tab(self) -> None:
        """Render student editing interface with course/lesson selection."""
        st.subheader("Edit Student Information")

        students = self.manager.get_all_students()
        student_options = {
            f"{name} (ID: {id})": (
                id,
                name,
                phone,
                status,
                current_lesson_id,
                current_course_id,
            )
            for id, name, phone, status, current_lesson_name, course_name, reg_date, current_lesson_id, current_course_id in students
        }

        if student_options:
            selected_student_key = st.selectbox(
                "Select Student to Edit",
                list(student_options.keys()),
                key="edit_student_select",
            )

            # Get the selected student data
            (
                student_id,
                current_name,
                current_phone,
                current_status,
                current_lesson_id,
                current_course_id,
            ) = student_options[selected_student_key]

            # Use the student ID in the form keys to make them unique
            col1, col2 = st.columns(2)

            with col1:
                new_name = st.text_input(
                    "Student Name",
                    value=current_name,
                    key=f"edit_student_name_{student_id}",
                )

                new_phone = st.text_input(
                    "Phone Number",
                    value=current_phone,
                    key=f"edit_student_phone_{student_id}",
                )

            with col2:
                # Course and lesson selection
                st.write("**Course & Lesson**")
                new_course_id, new_lesson_id = self._render_course_lesson_selection(
                    student_id, current_course_id, current_lesson_id
                )

            # Status update
            new_status = st.selectbox(
                "Status",
                ["Active", "Dropped Out", "Completed"],
                index=["Active", "Dropped Out", "Completed"].index(current_status)
                if current_status in ["Active", "Dropped Out", "Completed"]
                else 0,
                key=f"edit_student_status_{student_id}",
            )

            if st.button(
                "Update Student", type="primary", key=f"update_student_{student_id}"
            ):
                if new_name and new_course_id:
                    # Update student with course and lesson
                    success, message = self.manager.update_student_course_lesson(
                        student_id, new_name, new_phone, new_course_id, new_lesson_id
                    )
                    if success:
                        # Update status if changed
                        if new_status != current_status:
                            status_success, status_message = (
                                self._update_student_status(student_id, new_status)
                            )
                            if status_success:
                                st.success(
                                    f"Student updated successfully. {status_message}"
                                )
                            else:
                                st.error(
                                    f"Student info updated but status update failed: {status_message}"
                                )
                        else:
                            st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please enter student name and select a course")
        else:
            st.info("No students found")

    def _render_course_lesson_selection(
        self, student_id: int, current_course_id: int, current_lesson_id: int
    ) -> tuple:
        """Render course and lesson selection for student editing."""
        courses = self.manager.get_all_courses()

        if not courses:
            st.error("No courses available. Please add courses first.")
            return current_course_id, current_lesson_id

        # Create course options with current course selected by default
        course_options = {
            f"{name} (ID: {id})": id
            for id, name, description, course_type, lessons_per_day in courses
        }

        # Find the key for the current course
        current_course_key = None
        for key, cid in course_options.items():
            if cid == current_course_id:
                current_course_key = key
                break

        if not current_course_key and course_options:
            current_course_key = list(course_options.keys())[0]

        selected_course = st.selectbox(
            "Course",
            list(course_options.keys()),
            index=list(course_options.keys()).index(current_course_key)
            if current_course_key and current_course_key in course_options
            else 0,
            key=f"edit_student_course_{student_id}",
        )
        new_course_id = course_options[selected_course]

        # Lesson selection for the selected course
        lessons = self.manager.get_lessons_by_course(new_course_id)

        if lessons:
            lesson_options = {"Auto-select first lesson": None}
            lesson_options.update(
                {f"{name} (Order: {order})": id for id, name, days, order in lessons}
            )

            # Find the key for the current lesson
            current_lesson_key = None
            for key, lid in lesson_options.items():
                if lid == current_lesson_id:
                    current_lesson_key = key
                    break

            if not current_lesson_key:
                current_lesson_key = "Auto-select first lesson"

            selected_lesson = st.selectbox(
                "Current Lesson",
                list(lesson_options.keys()),
                index=list(lesson_options.keys()).index(current_lesson_key)
                if current_lesson_key in lesson_options
                else 0,
                key=f"edit_student_lesson_{student_id}",
            )
            new_lesson_id = lesson_options[selected_lesson]
        else:
            st.warning("No lessons available for this course")
            new_lesson_id = None

        return new_course_id, new_lesson_id

    def _update_student_status(
        self, student_id: int, new_status: str
    ) -> Tuple[bool, str]:
        """Update student status."""
        if new_status == "Dropped Out":
            return self.manager.dropout_student(student_id)
        else:
            return self.manager.db.execute_update(
                "UPDATE students SET status = ? WHERE id = ?", (new_status, student_id)
            )

    def _render_student_actions_tab(self) -> None:
        """Render student action controls."""
        st.subheader("Student Actions")

        students = self.manager.get_all_students()
        student_options = {
            f"{name} (ID: {id})": id
            for id, name, phone, status, lesson_name, course_name, reg_date, current_lesson_id, current_course_id in students
        }

        if student_options:
            selected_student = st.selectbox(
                "Select Student",
                list(student_options.keys()),
                key="student_actions_select",
            )
            student_id = student_options[selected_student]

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "Mark as Dropped Out",
                    type="secondary",
                    key=f"dropout_student_button_{student_id}",
                ):
                    success, message = self.manager.dropout_student(student_id)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

            with col2:
                self._render_lesson_reset(student_id)
        else:
            st.info("No students found")

    def _render_lesson_reset(self, student_id: int) -> None:
        """Render lesson reset interface."""
        lessons = self.manager.get_all_lessons()
        lesson_options = {
            f"{name} (ID: {id})": id for id, course_name, name, days, order in lessons
        }

        if lesson_options:
            selected_lesson = st.selectbox(
                "Reset to Lesson",
                list(lesson_options.keys()),
                key=f"reset_lesson_select_{student_id}",
            )
            lesson_id = lesson_options[selected_lesson]

            if st.button(
                "Reset Student to Lesson",
                type="secondary",
                key=f"reset_student_button_{student_id}",
            ):
                success, message = self.manager.reset_student_lesson(
                    student_id, lesson_id
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)
