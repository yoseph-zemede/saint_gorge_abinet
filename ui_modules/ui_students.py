# ui_students.py
"""
Student management UI components for Sunday School Management System
"""

from typing import Optional, Tuple

import pandas as pd
import streamlit as st

from ui_common import BaseUI, FormComponentsMixin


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
            students_df = pd.DataFrame(
                students,
                columns=[
                    "ID",
                    "Name",
                    "Phone",
                    "Status",
                    "Current Lesson",
                    "Course",
                    "Registration Date",
                ],
            )
            st.dataframe(
                students_df, use_container_width=True, key="view_students_table"
            )
        else:
            st.info("No students found")

    def _render_edit_student_tab(self) -> None:
        """Render student editing interface."""
        st.subheader("Edit Student Information")

        students = self.manager.get_all_students()
        student_options = {
            f"{name} (ID: {id})": (id, name, phone)
            for id, name, phone, status, lesson, course, reg_date in students
        }

        if student_options:
            selected_student = st.selectbox(
                "Select Student to Edit",
                list(student_options.keys()),
                key="edit_student_select",
            )
            student_id, current_name, current_phone = student_options[selected_student]

            col1, col2 = st.columns(2)

            with col1:
                new_name = st.text_input(
                    "Student Name", value=current_name, key="edit_student_name"
                )
            with col2:
                new_phone = st.text_input(
                    "Phone Number", value=current_phone, key="edit_student_phone"
                )

            if st.button("Update Student", type="primary", key="update_student_button"):
                if new_name:
                    success, message = self.manager.update_student(
                        student_id, new_name, new_phone
                    )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please enter student name")
        else:
            st.info("No students found")

    def _render_student_actions_tab(self) -> None:
        """Render student action controls."""
        st.subheader("Student Actions")

        students = self.manager.get_all_students()
        student_options = {
            f"{name} (ID: {id})": id
            for id, name, phone, status, lesson, course, reg_date in students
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
                    key="dropout_student_button",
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
                key="reset_lesson_select",
            )
            lesson_id = lesson_options[selected_lesson]

            if st.button(
                "Reset Student to Lesson", type="secondary", key="reset_student_button"
            ):
                success, message = self.manager.reset_student_lesson(
                    student_id, lesson_id
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)
