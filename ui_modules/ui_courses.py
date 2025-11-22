# ui_courses.py
"""
Course management UI components for Sunday School Management System
"""

from typing import Tuple

import pandas as pd
import streamlit as st

from .ui_common import BaseUI


class CoursesUI(BaseUI):
    """Course management functionality."""

    def render_courses_management(self) -> None:
        """Render courses management section."""
        self.render_section_header("📚 Courses Management")

        tab1, tab2, tab3 = st.tabs(
            ["Add Course", "View Courses", "Edit/Delete Courses"]
        )

        with tab1:
            self._render_add_course_tab()
        with tab2:
            self._render_view_courses_tab()
        with tab3:
            self._render_edit_delete_courses_tab()

    def _render_add_course_tab(self) -> None:
        """Render form for adding new courses."""
        st.subheader("Add New Course")

        col1, col2 = st.columns(2)

        with col1:
            course_name = st.text_input("Course Name", key="add_course_name")
            course_type = st.selectbox(
                "Course Type",
                ["single", "multiple"],
                format_func=lambda x: "Single Lesson"
                if x == "single"
                else "Multiple Lessons Per Day",
                help="Single: One lesson at a time. Multiple: Multiple lessons per day allowed.",
                key="add_course_type",
            )

        with col2:
            course_description = st.text_area(
                "Course Description", key="add_course_description"
            )

            # Only show lessons_per_day for multiple courses
            if course_type == "multiple":
                lessons_per_day = st.selectbox(
                    "Lessons Per Day",
                    [2, 3, 4, 5],
                    help="Number of lessons a student can take per day",
                    key="add_course_lessons_per_day",
                )
            else:
                lessons_per_day = 1

        if st.button("Add Course", type="primary", key="add_course_button"):
            self._handle_add_course_submission(
                course_name, course_description, course_type, lessons_per_day
            )

    def _handle_add_course_submission(
        self,
        course_name: str,
        course_description: str,
        course_type: str,
        lessons_per_day: int,
    ) -> None:
        """Handle course creation form submission."""
        if course_name:
            success, message = self.manager.add_course(
                course_name, course_description, course_type, lessons_per_day
            )
            if success:
                st.success(message)
            else:
                st.error(message)
        else:
            st.error("Please enter course name")

    def _render_view_courses_tab(self) -> None:
        """Render table displaying all courses."""
        st.subheader("All Courses")
        courses = self.manager.get_all_courses()

        if courses:
            # Format course type for better display
            formatted_courses = []
            for course in courses:
                id, name, description, course_type, lessons_per_day = course
                display_type = (
                    "Single"
                    if course_type == "single"
                    else f"Multiple ({lessons_per_day}/day)"
                )
                formatted_courses.append((id, name, description, display_type))

            courses_df = pd.DataFrame(
                formatted_courses, columns=["ID", "Name", "Description", "Type"]
            )
            st.dataframe(courses_df, use_container_width=True, key="view_courses_table")
        else:
            st.info("No courses found")

    def _render_edit_delete_courses_tab(self) -> None:
        """Render course editing and deletion interface."""
        st.subheader("Edit or Delete Courses")

        courses = self.manager.get_all_courses()
        course_options = {
            f"{name} (ID: {id})": (id, name, description, course_type, lessons_per_day)
            for id, name, description, course_type, lessons_per_day in courses
        }

        if course_options:
            selected_course_key = st.selectbox(
                "Select Course",
                list(course_options.keys()),
                key="edit_course_select"
            )

            # Get the selected course data
            course_data = course_options[selected_course_key]
            course_id, current_name, current_description, current_type, current_lessons_per_day = course_data

            col1, col2 = st.columns(2)

            with col1:
                self._render_course_edit_form(course_id, current_name, current_description, current_type, current_lessons_per_day)

            with col2:
                self._render_course_delete_section(course_id)
        else:
            st.info("No courses found")

    def _render_course_edit_form(
        self,
        course_id: int,
        current_name: str,
        current_description: str,
        current_type: str,
        current_lessons_per_day: int,
    ) -> None:
        """Render course editing form."""
        st.subheader(f"Edit Course: {current_name}")

        new_name = st.text_input(
            "Course Name",
            value=current_name,
            key=f"edit_course_name_{course_id}"
        )

        new_description = st.text_area(
            "Course Description",
            value=current_description or "",
            key=f"edit_course_description_{course_id}",
        )

        new_type = st.selectbox(
            "Course Type",
            ["single", "multiple"],
            index=0 if current_type == "single" else 1,
            format_func=lambda x: "Single Lesson" if x == "single" else "Multiple Lessons Per Day",
            key=f"edit_course_type_{course_id}",
        )

        # Only show lessons_per_day for multiple courses
        if new_type == "multiple":
            # Set default value based on current value
            default_lessons_index = [2, 3, 4, 5].index(current_lessons_per_day) if current_lessons_per_day in [2, 3, 4, 5] else 0
            new_lessons_per_day = st.selectbox(
                "Lessons Per Day",
                [2, 3, 4, 5],
                index=default_lessons_index,
                key=f"edit_course_lessons_per_day_{course_id}",
            )
        else:
            new_lessons_per_day = 1

        if st.button("Update Course", type="primary", key=f"update_course_{course_id}"):
            if new_name:
                success, message = self.manager.update_course(
                    course_id, new_name, new_description, new_type, new_lessons_per_day
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)
            else:
                st.error("Please enter course name")

    def _render_course_delete_section(self, course_id: int) -> None:
        """Render course deletion section."""
        st.warning("Danger Zone")
        if st.button("Delete Course", type="secondary", key="delete_course_button"):
            success, message = self.manager.delete_course(course_id)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)
