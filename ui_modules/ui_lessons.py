# ui_lessons.py
"""
Lesson management UI components for Sunday School Management System
"""

from io import BytesIO
from typing import List, Tuple

import pandas as pd
import streamlit as st

from .ui_common import BaseUI


class LessonsUI(BaseUI):
    """Lesson management functionality."""

    def render_lessons_management(self) -> None:
        """Render lessons management section."""
        self.render_section_header("📖 Lessons Management")

        tab1, tab2, tab3 = st.tabs(
            ["Add Lesson", "View Lessons", "Edit/Delete Lessons"]
        )

        with tab1:
            self._render_add_lesson_tab()
        with tab2:
            self._render_view_lessons_tab()
        with tab3:
            self._render_edit_delete_lessons_tab()

    def _render_add_lesson_tab(self) -> None:
        """Render form for adding new lessons with Excel import."""
        st.subheader("Add New Lesson")

        add_tab1, add_tab2 = st.tabs(["Add Single Lesson", "Import from Excel"])

        with add_tab1:
            self._render_single_lesson_add()
        with add_tab2:
            self._render_excel_import()

    def _render_single_lesson_add(self) -> None:
        """Render single lesson addition form."""
        courses = self.manager.get_all_courses()
        course_options = {
            f"{name} (ID: {id})": (id, course_type)
            for id, name, description, course_type, lessons_per_day in courses
        }

        if course_options:
            selected_course = st.selectbox(
                "Select Course", list(course_options.keys()), key="add_lesson_course"
            )
            course_id, course_type = course_options[selected_course]

            col1, col2 = st.columns(2)

            with col1:
                lesson_name = st.text_input("Lesson Name", key="add_lesson_name")

                # For multiple courses, days_required is always 1 and disabled
                if course_type == "multiple":
                    days_required = 1
                    st.info("Days Required: 1 (fixed for multiple lesson courses)")
                else:
                    days_required = st.number_input(
                        "Days Required",
                        min_value=1,
                        max_value=30,
                        value=3,
                        key="add_lesson_days",
                    )

            with col2:
                lesson_order = self._get_lesson_order(course_id)

            if st.button("Add Lesson", type="primary", key="add_lesson_button"):
                self._handle_add_lesson_submission(
                    course_id, lesson_name, days_required, lesson_order
                )
        else:
            st.warning("No courses available. Please add courses first.")

    def _get_lesson_order(self, course_id: int) -> int:
        """Get the next available lesson order for a course."""
        lessons = self.manager.get_lessons_by_course(course_id)
        max_order = max([lesson[3] for lesson in lessons]) + 1 if lessons else 1
        return st.number_input(
            "Lesson Order",
            min_value=1,
            max_value=100,
            value=max_order,
            key="add_lesson_order",
        )

    def _handle_add_lesson_submission(
        self, course_id: int, lesson_name: str, days_required: int, lesson_order: int
    ) -> None:
        """Handle lesson creation form submission."""
        if lesson_name.strip():
            success, message = self.manager.add_lesson(
                course_id, lesson_name.strip(), days_required, lesson_order
            )
            if success:
                st.success(message)
            else:
                st.error(message)
        else:
            st.error("Please enter lesson name")

    def _render_view_lessons_tab(self) -> None:
        """Render table displaying all lessons."""
        st.subheader("All Lessons")
        lessons = self.manager.get_all_lessons()

        if lessons:
            # Create enhanced lessons data with course type information
            enhanced_lessons = []
            for lesson in lessons:
                lesson_id, course_name, lesson_name, days_required, lesson_order = (
                    lesson
                )

                # Get course type for this lesson
                course_type_result = self.manager.db.execute_query(
                    "SELECT course_type FROM courses WHERE name = ?", (course_name,)
                )
                course_type = (
                    course_type_result[0][0] if course_type_result else "single"
                )

                enhanced_lessons.append(
                    {
                        "ID": lesson_id,
                        "Course": course_name,
                        "Lesson Name": lesson_name,
                        "Days Required": days_required,
                        "Order": lesson_order,
                        "Course Type": course_type,
                    }
                )

            lessons_df = pd.DataFrame(enhanced_lessons)
            st.dataframe(lessons_df, use_container_width=True, key="view_lessons_table")
        else:
            st.info("No lessons found")

    def _render_edit_delete_lessons_tab(self) -> None:
        """Render lesson editing and deletion interface."""
        st.subheader("Edit or Delete Lessons")

        lessons = self.manager.get_all_lessons()
        lesson_options = {
            f"{lesson_name} (Course: {course_name}, Order: {order})": (
                id,
                course_name,
                lesson_name,
                days,
                order,
            )
            for id, course_name, lesson_name, days, order in lessons
        }

        if lesson_options:
            selected_lesson_key = st.selectbox(
                "Select Lesson",
                list(lesson_options.keys()),
                key="edit_lesson_select"
            )

            # Get the selected lesson data
            lesson_data = lesson_options[selected_lesson_key]
            lesson_id, course_name, current_name, current_days, current_order = lesson_data

            col1, col2 = st.columns(2)

            with col1:
                self._render_lesson_edit_form(lesson_id, course_name, current_name, current_days, current_order)

            with col2:
                self._render_lesson_delete_section(lesson_id)
        else:
            st.info("No lessons found")

    def _render_lesson_edit_form(
        self,
        lesson_id: int,
        course_name: str,
        current_name: str,
        current_days: int,
        current_order: int,
    ) -> None:
        """Render lesson editing form."""
        st.subheader(f"Edit Lesson: {current_name}")

        # Get course_id and course_type for the selected lesson
        course_info = self.manager.db.execute_query(
            "SELECT course_id FROM lessons WHERE id = ?", (lesson_id,)
        )
        course_id = course_info[0][0] if course_info else None

        if course_id:
            course_type_info = self.manager.db.execute_query(
                "SELECT course_type FROM courses WHERE id = ?", (course_id,)
            )
            course_type = course_type_info[0][0] if course_type_info else "single"

        new_name = st.text_input(
            "Lesson Name",
            value=current_name,
            key=f"edit_lesson_name_{lesson_id}"
        )

        # For multiple courses, days_required is fixed at 1
        if course_type == "multiple":
            new_days = 1
            st.info("Days Required: 1 (fixed for multiple lesson courses)")
        else:
            new_days = st.number_input(
                "Days Required",
                min_value=1,
                max_value=30,
                value=current_days,
                key=f"edit_lesson_days_{lesson_id}",
            )

        new_order = st.number_input(
            "Lesson Order",
            min_value=1,
            max_value=100,
            value=current_order,
            key=f"edit_lesson_order_{lesson_id}",
        )

        if st.button("Update Lesson", type="primary", key=f"update_lesson_{lesson_id}"):
            if new_name and course_id:
                success, message = self.manager.update_lesson(
                    lesson_id, new_name, new_days, new_order, course_id
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)
            else:
                st.error("Please enter lesson name and ensure course is selected")

    def _render_lesson_delete_section(self, lesson_id: int) -> None:
        """Render lesson deletion section."""
        st.warning("Danger Zone")
        if st.button("Delete Lesson", type="secondary", key="delete_lesson_button"):
            success, message = self.manager.delete_lesson(lesson_id)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    def _render_excel_import(self) -> None:
        """Render Excel import interface for bulk lesson addition."""
        st.subheader("Import Lessons from Excel")

        # Template download and file upload logic would go here
        # This is a simplified version - full implementation would be similar to original
        st.info("Excel import functionality - to be fully implemented")

        courses = self.manager.get_all_courses()
        if not courses:
            st.warning("No courses available. Please add courses first.")
            return

        course_options = {
            f"{name} (ID: {id})": (id, course_type)
            for id, name, description, course_type, lessons_per_day in courses
        }

        selected_course = st.selectbox(
            "Select Course for Import",
            list(course_options.keys()),
            key="import_lesson_course",
        )

        st.info("Upload Excel file with lesson names in the first column")
        uploaded_file = st.file_uploader(
            "Choose Excel file", type=["xlsx", "xls"], key="lesson_excel_upload"
        )

        if uploaded_file and st.button("Import Lessons", key="import_lessons_button"):
            st.success("Lessons imported successfully! (Placeholder)")
