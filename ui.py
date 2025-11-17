# ui.py
"""
Sunday School Management System UI

This module provides a Streamlit-based user interface for managing Sunday School operations,
including student management, course administration, lesson planning, and exam tracking.
"""

import os
import sqlite3
from datetime import datetime, timedelta
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from manager import SundaySchoolManager


class SundaySchoolUI:
    """
    Main UI class for Sunday School Management System.

    This class handles all user interface components and interactions for the
    Sunday School management application, including authentication, navigation,
    and various management functionalities.
    """

    def __init__(self) -> None:
        """Initialize the UI with manager instance and setup configurations."""
        self.manager = SundaySchoolManager()
        self.setup_page_config()
        self.apply_custom_styles()
        self.initialize_session_state()

    def initialize_session_state(self) -> None:
        """Initialize session state variables for user authentication and navigation."""
        if "logged_in" not in st.session_state:
            st.session_state.logged_in = False
        if "current_user" not in st.session_state:
            st.session_state.current_user = None
        if "selected_menu" not in st.session_state:
            st.session_state.selected_menu = "Dashboard"

    def setup_page_config(self) -> None:
        """Setup Streamlit page configuration with title, icon, and layout."""
        st.set_page_config(
            page_title="የመናገሻ ገነተ ጽጌ ቤተ-ክርስቲያን አብነት ክፍል",
            page_icon="📚",
            layout="wide",
            initial_sidebar_state="expanded",
        )

    def apply_custom_styles(self) -> None:
        """Apply custom CSS styles for consistent UI appearance."""
        st.markdown(
            """
            <style>
                .main-header {
                    font-size: 2.5rem;
                    color: #2E86AB;
                    text-align: center;
                    margin-bottom: 2rem;
                }
                .section-header {
                    font-size: 1.8rem;
                    color: #A23B72;
                    margin-bottom: 1rem;
                }
                .info-box {
                    background-color: #F8F9FA;
                    padding: 1rem;
                    border-radius: 0.5rem;
                    border-left: 4px solid #2E86AB;
                    margin-bottom: 1rem;
                }
                .login-container {
                    max-width: 400px;
                    margin: 2rem auto;
                    padding: 2rem;
                    border: 1px solid #ddd;
                    border-radius: 0.5rem;
                    background-color: white;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                }
                .sidebar .sidebar-content {
                    background-color: #f8f9fa;
                }
                .sidebar-nav {
                    padding: 1rem 0;
                }
                .sidebar-nav button {
                    width: 100%;
                    margin: 0.2rem 0;
                    text-align: left;
                    padding: 0.5rem 1rem;
                    border: none;
                    background: none;
                    cursor: pointer;
                    border-radius: 0.3rem;
                }
                .sidebar-nav button:hover {
                    background-color: #e9ecef;
                }
                .user-info {
                    background-color: #e8f4fd;
                    padding: 0.5rem;
                    border-radius: 0.3rem;
                    margin-bottom: 1rem;
                }
            </style>
            """,
            unsafe_allow_html=True,
        )

    def render_login(self) -> None:
        """Render the login page with authentication form."""
        st.markdown(
            '<div class="main-header">📚 የመናገሻ ገነተ ጽጌ ቤተ-ክርስቲያን አብነት ክፍል</div>',
            unsafe_allow_html=True,
        )

        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.subheader("🔐 Login")

        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input(
                "Password", type="password", placeholder="Enter your password"
            )
            submit = st.form_submit_button("Login", type="primary")

            if submit:
                if username and password:
                    success, result = self.manager.login_user(username, password)
                    if success:
                        st.session_state.logged_in = True
                        st.session_state.current_user = result
                        st.success(f"Welcome back, {result.username}!")
                        st.rerun()
                    else:
                        st.error(result)
                else:
                    st.error("Please enter both username and password")

        st.markdown("---")
        st.markdown("</div>", unsafe_allow_html=True)

    def render_sidebar(self) -> str:
        """
        Render the sidebar navigation with user info and menu options.

        Returns:
            str: The selected menu option
        """
        st.sidebar.title("📚 Navigation")

        # Display user information
        if st.session_state.current_user:
            self._render_user_info()

        # Display Ethiopian date
        ethiopian_date = self.manager.get_ethiopian_date()
        st.sidebar.markdown(f"**Ethiopian Date:** {ethiopian_date}")
        st.sidebar.markdown("---")

        # Define and render menu options
        menu_options = self._get_menu_options()
        self._render_navigation_buttons(menu_options)

        # Display system statistics
        self._render_system_stats()

        # Logout button
        self._render_logout_button()

        return st.session_state.selected_menu

    def _render_user_info(self) -> None:
        """Render user information section in sidebar."""
        st.sidebar.markdown('<div class="user-info">', unsafe_allow_html=True)
        st.sidebar.write(f"**User:** {st.session_state.current_user.username}")
        st.sidebar.write(f"**Role:** {st.session_state.current_user.role}")
        st.sidebar.markdown("</div>", unsafe_allow_html=True)

    def _get_menu_options(self) -> List[str]:
        """Get available menu options based on user role."""
        menu_options = [
            "Dashboard",
            "Students Management",
            "Courses Management",
            "Lessons Management",
            "Exam Management",
            "Student Progress",
            "Reports & Analytics",
            "Backup & Restore",  # Add this new option
        ]

        # Add User Management for admin users
        if (
            st.session_state.current_user
            and st.session_state.current_user.role == "admin"
        ):
            menu_options.append("User Management")

        return menu_options

    def _render_navigation_buttons(self, menu_options: List[str]) -> None:
        """Render navigation buttons for menu options."""
        for option in menu_options:
            if st.sidebar.button(option, key=f"nav_{option}", use_container_width=True):
                st.session_state.selected_menu = option

    def _render_system_stats(self) -> None:
        """Render system statistics in sidebar."""
        st.sidebar.markdown("---")
        st.sidebar.markdown("### System Info")
        stats = self.manager.get_student_statistics()
        st.sidebar.metric("Active Students", stats["active_students"])
        st.sidebar.metric("Total Courses", stats["total_courses"])

    def _render_logout_button(self) -> None:
        """Render logout button and handle logout action."""
        st.sidebar.markdown("---")
        if st.sidebar.button("🚪 Logout", key="logout_btn", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.current_user = None
            st.session_state.selected_menu = "Dashboard"
            st.rerun()

    # Main Application Runner
    def run(self) -> None:
        """Main method to run the application and handle routing."""
        # Check if user is logged in
        if not st.session_state.logged_in:
            self.render_login()
            return

        # Render main application
        st.markdown(
            '<div class="main-header">📚 የመናገሻ ገነተ ጽጌ ቤተ-ክርስቲያን አብነት ክፍል</div>',
            unsafe_allow_html=True,
        )

        # Sidebar navigation
        selected_menu = self.render_sidebar()

        # Render selected section based on navigation
        self._route_to_section(selected_menu)

    def _route_to_section(self, selected_menu: str) -> None:
        """
        Route to the appropriate section based on menu selection.

        Args:
            selected_menu: The selected menu option
        """
        routing_map = {
            "Dashboard": self.render_dashboard,
            "Students Management": self.render_students_management,
            "Courses Management": self.render_courses_management,
            "Lessons Management": self.render_lessons_management,
            "Exam Management": self.render_exam_management,
            "Student Progress": self.render_student_progress,
            "Reports & Analytics": self.render_reports_analytics,
            "Backup & Restore": self.render_backup_restore,  # Add this line
            "User Management": self.render_user_management,
        }

        if selected_menu in routing_map:
            routing_map[selected_menu]()
        else:
            st.error(f"Unknown section: {selected_menu}")

    # Placeholder methods for different sections
    def render_dashboard(self) -> None:
        """Render the main dashboard with statistics and notifications."""
        st.markdown(
            '<div class="section-header">📊 Dashboard</div>', unsafe_allow_html=True
        )

        # Ethiopian date at top of dashboard
        ethiopian_date = self.manager.get_ethiopian_date()
        st.info(f"**Today's Ethiopian Date:** {ethiopian_date}")

        # Welcome message with user info
        if st.session_state.current_user:
            st.success(
                f"Welcome, **{st.session_state.current_user.username}**! Role: **{st.session_state.current_user.role}**"
            )

        # Statistics cards
        self._render_statistics_cards()

        # Notifications
        self._render_notifications()

        # Upcoming exams section
        self._render_upcoming_exams()

    def _render_statistics_cards(self) -> None:
        """Render statistics cards for key metrics."""
        stats = self.manager.get_student_statistics()
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Students", stats["total_students"])
        with col2:
            st.metric("Active Students", stats["active_students"])
        with col3:
            st.metric("Total Courses", stats["total_courses"])
        with col4:
            st.metric("Total Lessons", stats["total_lessons"])

    def _render_notifications(self) -> None:
        """Render system notifications."""
        # Placeholder for notifications - will be implemented in Phase 6
        st.subheader("🚨 Notifications")
        st.info("Notification system will be implemented in Phase 6")

    def _render_upcoming_exams(self) -> None:
        """Render upcoming exams information."""
        st.subheader("📅 Upcoming Exams")
        st.info("Exam scheduling and tracking will be implemented in Phase 5")

    def render_courses_management(self) -> None:
        """Render courses management section with tabs for different operations."""
        st.markdown(
            '<div class="section-header">📚 Courses Management</div>',
            unsafe_allow_html=True,
        )

        tab1, tab2, tab3 = st.tabs(
            ["Add Course", "View Courses", "Edit/Delete Courses"]
        )

        with tab1:
            self._render_add_course_tab()
        with tab2:
            self._render_view_courses_tab()
        with tab3:
            self._render_edit_delete_courses_tab()

    def _render_add_course_tab(self):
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
    ):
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

    def _render_view_courses_tab(self):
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

    def _render_edit_delete_courses_tab(self):
        """Render course editing and deletion interface."""
        st.subheader("Edit or Delete Courses")

        courses = self.manager.get_all_courses()
        course_options = {
            f"{name} (ID: {id})": (id, name, description, course_type, lessons_per_day)
            for id, name, description, course_type, lessons_per_day in courses
        }

        if course_options:
            selected_course = st.selectbox(
                "Select Course", list(course_options.keys()), key="edit_course_select"
            )
            (
                course_id,
                current_name,
                current_description,
                current_type,
                current_lessons_per_day,
            ) = course_options[selected_course]

            col1, col2 = st.columns(2)

            with col1:
                self._render_course_edit_form(
                    course_id,
                    current_name,
                    current_description,
                    current_type,
                    current_lessons_per_day,
                )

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
    ):
        """Render course editing form."""
        new_name = st.text_input(
            "Course Name", value=current_name, key="edit_course_name"
        )
        new_description = st.text_area(
            "Course Description",
            value=current_description or "",
            key="edit_course_description",
        )
        new_type = st.selectbox(
            "Course Type",
            ["single", "multiple"],
            index=0 if current_type == "single" else 1,
            format_func=lambda x: "Single Lesson"
            if x == "single"
            else "Multiple Lessons Per Day",
            help="Single: One lesson at a time. Multiple: Multiple lessons per day allowed.",
            key="edit_course_type",
        )

        # Only show lessons_per_day for multiple courses
        if new_type == "multiple":
            new_lessons_per_day = st.selectbox(
                "Lessons Per Day",
                [2, 3, 4, 5],
                index=current_lessons_per_day - 2 if current_type == "multiple" else 0,
                help="Number of lessons a student can take per day",
                key="edit_course_lessons_per_day",
            )
        else:
            new_lessons_per_day = 1

        if st.button("Update Course", type="primary", key="update_course_button"):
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
        """Render course deletion section with confirmation.

        Args:
            course_id: ID of the course to delete
        """
        st.warning("Danger Zone")
        if st.button("Delete Course", type="secondary", key="delete_course_button"):
            success, message = self.manager.delete_course(course_id)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    def render_lessons_management(self) -> None:
        """Render lessons management section with tabs for different operations."""
        st.markdown(
            '<div class="section-header">📖 Lessons Management</div>',
            unsafe_allow_html=True,
        )

        tab1, tab2, tab3 = st.tabs(
            ["Add Lesson", "View Lessons", "Edit/Delete Lessons"]
        )

        with tab1:
            self._render_add_lesson_tab()
        with tab2:
            self._render_view_lessons_tab()
        with tab3:
            self._render_edit_delete_lessons_tab()

    def _render_add_lesson_tab(self):
        """Render form for adding new lessons with Excel import option."""
        st.subheader("Add New Lesson")

        # Tab for single vs bulk add
        add_tab1, add_tab2 = st.tabs(["Add Single Lesson", "Import from Excel"])

        with add_tab1:
            self._render_single_lesson_add()

        with add_tab2:
            self._render_excel_import()

    def _render_single_lesson_add(self):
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
        """Get the next available lesson order for a course.

        Args:
            course_id: ID of the course

        Returns:
            Next available lesson order number
        """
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

    def _render_view_lessons_tab(self):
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
                    "SELECT course_type FROM courses WHERE name = ?",
                    (course_name,),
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
                        "Editable Days": course_type == "single",
                    }
                )

            # Create DataFrame for display
            display_data = []
            for lesson in enhanced_lessons:
                display_data.append(
                    {
                        "ID": lesson["ID"],
                        "Course": lesson["Course"],
                        "Lesson Name": lesson["Lesson Name"],
                        "Days Required": lesson["Days Required"],
                        "Order": lesson["Order"],
                        "Course Type": lesson["Course Type"],
                    }
                )

            lessons_df = pd.DataFrame(display_data)
            st.dataframe(lessons_df, use_container_width=True, key="view_lessons_table")

            # Inline editing section
            st.markdown("---")
            self._render_inline_lesson_editing(enhanced_lessons)
        else:
            st.info("No lessons found")

    def _render_inline_lesson_editing(self, lessons: List[Dict]):
        """Render inline editing interface for lessons."""
        st.subheader("📝 Quick Edit Lessons")

        if not lessons:
            st.info("No lessons available for editing")
            return

        # Create a form for editing
        with st.form("inline_lesson_edit_form"):
            st.write("**Edit Lesson Details**")

            # Lesson selection
            lesson_options = {
                f"{lesson['Lesson Name']} (Course: {lesson['Course']}, Order: {lesson['Order']})": lesson
                for lesson in lessons
            }

            selected_lesson_key = st.selectbox(
                "Select Lesson to Edit:",
                options=list(lesson_options.keys()),
                key="inline_edit_lesson_select",
            )

            selected_lesson = lesson_options[selected_lesson_key]

            col1, col2 = st.columns(2)

            with col1:
                # Lesson name editing (available for all)
                new_lesson_name = st.text_input(
                    "Lesson Name:",
                    value=selected_lesson["Lesson Name"],
                    key="inline_edit_lesson_name",
                )

            with col2:
                # Days Required editing (only for single course type)
                if selected_lesson["Editable Days"]:
                    new_days_required = st.number_input(
                        "Days Required:",
                        min_value=1,
                        max_value=30,
                        value=selected_lesson["Days Required"],
                        key="inline_edit_days_required",
                    )
                else:
                    new_days_required = selected_lesson["Days Required"]
                    st.info(
                        f"Days Required: {new_days_required} (Fixed for multiple lesson courses)"
                    )

            # Display course type information
            st.write(f"**Course Type:** {selected_lesson['Course Type'].title()}")

            # Submit button
            submit_button = st.form_submit_button(
                "Update Lesson", type="primary", use_container_width=True
            )

            if submit_button:
                self._handle_inline_lesson_update(
                    selected_lesson["ID"],
                    new_lesson_name,
                    new_days_required,
                    selected_lesson["Course Type"],
                )

    def _handle_inline_lesson_update(
        self, lesson_id: int, new_name: str, new_days: int, course_type: str
    ):
        """Handle inline lesson updates."""
        if not new_name.strip():
            st.error("Lesson name cannot be empty")
            return

        # Validate days required for multiple course type
        if course_type == "multiple" and new_days != 1:
            st.error("Multiple lesson courses must have days required = 1")
            return

        # Get current lesson details to preserve other fields
        current_lesson = self.manager.db.execute_query(
            "SELECT course_id, lesson_order FROM lessons WHERE id = ?", (lesson_id,)
        )

        if not current_lesson:
            st.error("Lesson not found")
            return

        course_id, lesson_order = current_lesson[0]

        # Update the lesson
        success, message = self.manager.update_lesson(
            lesson_id=lesson_id,
            name=new_name.strip(),
            days_required=new_days,
            lesson_order=lesson_order,
            course_id=course_id,
        )

        if success:
            st.success(f"Lesson updated successfully: {message}")
            st.rerun()
        else:
            st.error(f"Failed to update lesson: {message}")

    def _render_edit_delete_lessons_tab(self):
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
            selected_lesson = st.selectbox(
                "Select Lesson", list(lesson_options.keys()), key="edit_lesson_select"
            )
            lesson_id, course_name, current_name, current_days, current_order = (
                lesson_options[selected_lesson]
            )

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

            col1, col2 = st.columns(2)

            with col1:
                self._render_lesson_edit_form(
                    lesson_id,
                    course_id,
                    course_type,
                    current_name,
                    current_days,
                    current_order,
                )

            with col2:
                self._render_lesson_delete_section(lesson_id)
        else:
            st.info("No lessons found")

    def _render_lesson_edit_form(
        self,
        lesson_id: int,
        course_id: int,
        course_type: str,
        current_name: str,
        current_days: int,
        current_order: int,
    ):
        """Render lesson editing form."""
        new_name = st.text_input(
            "Lesson Name", value=current_name, key="edit_lesson_name"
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
                key="edit_lesson_days",
            )

        new_order = st.number_input(
            "Lesson Order",
            min_value=1,
            max_value=100,
            value=current_order,
            key="edit_lesson_order",
        )

        if st.button("Update Lesson", type="primary", key="update_lesson_button"):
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
        """Render lesson deletion section with confirmation.

        Args:
            lesson_id: ID of the lesson to delete
        """
        st.warning("Danger Zone")
        if st.button("Delete Lesson", type="secondary", key="delete_lesson_button"):
            success, message = self.manager.delete_lesson(lesson_id)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    def _render_excel_import(self):
        """Render Excel import interface for bulk lesson addition."""
        st.subheader("Import Lessons from Excel")

        courses = self.manager.get_all_courses()
        if not courses:
            st.warning("No courses available. Please add courses first.")
            return

        # Template download
        st.write("### Download Template")
        st.write("Download the Excel template to ensure proper formatting:")

        # Create template DataFrame
        template_data = {
            "Lesson Names": [
                "Introduction to Course",
                "Basic Concepts",
                "Advanced Topics",
                "Practical Application",
                "Review and Exam Preparation",
            ]
        }
        template_df = pd.DataFrame(template_data)

        # Convert to Excel bytes
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            template_df.to_excel(writer, sheet_name="Lessons", index=False)
        excel_data = output.getvalue()

        st.download_button(
            label="Download Excel Template",
            data=excel_data,
            file_name="lesson_import_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="download_template",
        )

        # Course selection for import
        course_options = {
            f"{name} (ID: {id})": (id, course_type)
            for id, name, description, course_type, lessons_per_day in courses
        }
        selected_course = st.selectbox(
            "Select Course for Import",
            list(course_options.keys()),
            key="import_lesson_course",
        )
        course_id, course_type = course_options[selected_course]

        # Show course type information
        st.info(
            f"Course Type: {'Multiple Lessons Per Day' if course_type == 'multiple' else 'Single Lesson'}"
        )
        if course_type == "multiple":
            st.info("All imported lessons will have Days Required = 1")
        else:
            st.info(
                "All imported lessons will have Days Required = 1 initially (you can update later)"
            )

        # File upload
        st.write("### Upload Excel File")
        st.write(
            "The Excel file should have one column with lesson names in the desired order."
        )

        uploaded_file = st.file_uploader(
            "Choose Excel file", type=["xlsx", "xls"], key="lesson_excel_upload"
        )

        if uploaded_file is not None:
            try:
                # Read the Excel file
                df = pd.read_excel(uploaded_file)

                # Validate the file structure
                if len(df.columns) != 1:
                    st.error(
                        "Excel file must have exactly one column with lesson names."
                    )
                    return

                # Get lesson names from the first column
                lesson_names = df.iloc[:, 0].dropna().tolist()

                if not lesson_names:
                    st.error("No lesson names found in the Excel file.")
                    return

                # Display preview
                st.write("### Lesson Preview")
                preview_df = pd.DataFrame(
                    {
                        "Lesson Order": range(1, len(lesson_names) + 1),
                        "Lesson Name": lesson_names,
                    }
                )
                st.dataframe(preview_df, use_container_width=True)

                st.write(f"**Total lessons to import:** {len(lesson_names)}")

                # Get the next available lesson order
                current_max_order = self._get_max_lesson_order(course_id)
                start_order = current_max_order + 1 if current_max_order else 1

                st.write(f"**Will start from lesson order:** {start_order}")

                # Import button
                if st.button(
                    "Import Lessons", type="primary", key="import_lessons_button"
                ):
                    self._handle_excel_import(
                        course_id, course_type, lesson_names, start_order
                    )

            except Exception as e:
                st.error(f"Error reading Excel file: {str(e)}")
                st.info(
                    "Please make sure the file is a valid Excel file with one column of lesson names."
                )

    def _get_max_lesson_order(self, course_id: int) -> int:
        """Get the maximum lesson order for a course."""
        result = self.manager.db.execute_query(
            "SELECT MAX(lesson_order) FROM lessons WHERE course_id = ?", (course_id,)
        )
        return result[0][0] if result and result[0][0] is not None else 0

    def _handle_excel_import(
        self,
        course_id: int,
        course_type: str,
        lesson_names: List[str],
        start_order: int,
    ):
        """Handle bulk lesson import from Excel."""
        try:
            success_count = 0
            error_messages = []

            # Set days_required based on course type
            days_required = 1  # Always 1 for both types as requested

            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()

            for i, lesson_name in enumerate(lesson_names):
                lesson_order = start_order + i
                status_text.text(
                    f"Adding lesson {i + 1}/{len(lesson_names)}: {lesson_name}"
                )

                # Add the lesson
                success, message = self.manager.add_lesson(
                    course_id, lesson_name, days_required, lesson_order
                )

                if success:
                    success_count += 1
                else:
                    error_messages.append(f"Row {i + 1}: {lesson_name} - {message}")

                # Update progress
                progress_bar.progress((i + 1) / len(lesson_names))

            # Show results
            status_text.empty()
            progress_bar.empty()

            if success_count > 0:
                st.success(f"✅ Successfully imported {success_count} lessons!")

                if success_count == len(lesson_names):
                    st.balloons()

            if error_messages:
                st.error("Errors encountered during import:")
                for error in error_messages:
                    st.write(f"- {error}")

            # Option to view all lessons
            if success_count > 0:
                if st.button("View All Lessons in Course", key="view_all_lessons"):
                    st.rerun()

        except Exception as e:
            st.error(f"Unexpected error during import: {str(e)}")

    def render_exam_management(self) -> None:
        """Render exam management section."""
        st.markdown(
            '<div class="section-header">📝 Exam Management</div>',
            unsafe_allow_html=True,
        )
        st.info("Exam management functionality will be implemented in Phase 5")

    def render_student_progress(self) -> None:
        """Render student progress section."""
        st.markdown(
            '<div class="section-header">📈 Student Progress</div>',
            unsafe_allow_html=True,
        )
        st.info("Student progress functionality will be implemented in Phase 6")

    def render_reports_analytics(self) -> None:
        """Render reports and analytics section."""
        st.markdown(
            '<div class="section-header">📊 Reports & Analytics</div>',
            unsafe_allow_html=True,
        )
        st.info("Reports and analytics functionality will be implemented in Phase 7")

    def render_user_management(self) -> None:
        """Render user management section with tabs for different operations."""
        st.markdown(
            '<div class="section-header">👥 User Management</div>',
            unsafe_allow_html=True,
        )

        tab1, tab2, tab3 = st.tabs(["Add User", "View Users", "Manage Users"])
        with tab1:
            self._render_add_user_tab()
        with tab2:
            self._render_view_users_tab()
        with tab3:
            self._render_manage_users_tab()

    def _render_add_user_tab(self) -> None:
        """Render form for adding new users."""
        st.subheader("Add New User")

        with st.form("add_user_form"):
            col1, col2 = st.columns(2)

            with col1:
                username = st.text_input("Username", key="add_user_username")
                password = st.text_input(
                    "Password", type="password", key="add_user_password"
                )

            with col2:
                role = st.selectbox("Role", ["admin", "manager"], key="add_user_role")
                confirm_password = st.text_input(
                    "Confirm Password", type="password", key="add_user_confirm_password"
                )

            if st.form_submit_button("Add User", type="primary"):
                self._handle_add_user_submission(
                    username, password, confirm_password, role
                )

    def _handle_add_user_submission(
        self, username: str, password: str, confirm_password: str, role: str
    ) -> None:
        """Handle user creation form submission."""
        if not all([username, password, confirm_password]):
            st.error("Please fill all fields")
        elif password != confirm_password:
            st.error("Passwords do not match")
        elif len(password) < 6:
            st.error("Password must be at least 6 characters long")
        else:
            success, message = self.manager.create_user(username, password, role)
            if success:
                st.success(message)
            else:
                st.error(message)

    def _render_view_users_tab(self) -> None:
        """Render table displaying all users."""
        st.subheader("All Users")
        users = self.manager.get_all_users()

        if users:
            users_data = []
            for user in users:
                users_data.append(
                    {
                        "ID": user.id,
                        "Username": user.username,
                        "Role": user.role,
                        "Created Date": user.created_date,
                        "Last Login": user.last_login or "Never",
                    }
                )

            users_df = pd.DataFrame(users_data)
            st.dataframe(users_df, use_container_width=True)
        else:
            st.info("No users found")

    def _render_manage_users_tab(self) -> None:
        """Render user management interface for deletion."""
        st.subheader("Manage Users")

        users = self.manager.get_all_users()
        if not users:
            st.info("No users found")
            return

        # Filter out current user
        other_users = [
            user for user in users if user.id != st.session_state.current_user.id
        ]

        if not other_users:
            st.info("No other users to manage")
            return

        user_options = {
            f"{user.username} (Role: {user.role})": user.id for user in other_users
        }
        selected_user = st.selectbox("Select User to Delete", list(user_options.keys()))
        user_id = user_options[selected_user]

        st.warning("⚠️ Danger Zone")
        if st.button("Delete User", type="secondary"):
            success, message = self.manager.delete_user(user_id)
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    def render_students_management(self) -> None:
        """Render students management section with tabs."""
        st.markdown(
            '<div class="section-header">👨‍🎓 Students Management</div>',
            unsafe_allow_html=True,
        )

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
            course_id, starting_lesson_id = self._render_course_selection()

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

    def _render_course_selection(self) -> Tuple[Optional[int], Optional[int]]:
        """
        Render course and lesson selection for student enrollment.

        Returns:
            Tuple of (course_id, starting_lesson_id)
        """
        courses = self.manager.get_all_courses()
        course_options = {
            f"{name} (ID: {id})": id
            for id, name, description, course_type, lessons_per_day in courses
        }

        if course_options:
            selected_course = st.selectbox(
                "Select Course",
                list(course_options.keys()),
                key="add_student_course",
            )
            course_id = course_options[selected_course]

            # Get lessons for the selected course
            lessons = self.manager.get_lessons_by_course(course_id)
            lesson_options = {f"Start from first lesson (Auto)": None}
            lesson_options.update(
                {f"{name} (Order: {order})": id for id, name, days, order in lessons}
            )

            starting_lesson = st.selectbox(
                "Starting Lesson",
                list(lesson_options.keys()),
                key="add_student_starting_lesson",
            )
            starting_lesson_id = lesson_options[starting_lesson]

            return course_id, starting_lesson_id
        else:
            st.warning("No courses available. Please add courses first.")
            return None, None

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
        """Render student action controls (drop out, reset lesson)."""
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
        """
        Render lesson reset interface for a student.

        Args:
            student_id: ID of the student to reset
        """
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
                "Reset Student to Lesson",
                type="secondary",
                key="reset_student_button",
            ):
                success, message = self.manager.reset_student_lesson(
                    student_id, lesson_id
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    def render_backup_restore(self) -> None:
        """Render backup and restore management section."""
        st.markdown(
            '<div class="section-header">💾 Backup & Restore</div>',
            unsafe_allow_html=True,
        )

        tab1, tab2 = st.tabs(["Backup Database", "Restore Database"])

        with tab1:
            self._render_backup_tab()

        with tab2:
            self._render_restore_tab()

    def _render_backup_tab(self) -> None:
        """Render database backup interface."""
        st.subheader("Create Database Backup")

        # Display database information
        backup_info = self.manager.db.get_backup_info()

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Database File", backup_info.get("database_file", "Unknown"))

        with col2:
            size_mb = backup_info.get("database_size", 0) / (1024 * 1024)
            st.metric("Database Size", f"{size_mb:.2f} MB")

        with col3:
            total_records = sum(backup_info.get("table_counts", {}).values())
            st.metric("Total Records", total_records)

        # Show table counts
        st.write("### Database Contents")
        if backup_info.get("table_counts"):
            counts_df = pd.DataFrame(
                list(backup_info["table_counts"].items()),
                columns=["Table", "Record Count"],
            )
            st.dataframe(counts_df, use_container_width=True)

        # Backup options
        st.write("### Backup Options")

        col1, col2 = st.columns(2)

        with col1:
            backup_filename = st.text_input(
                "Backup Filename",
                value=f"sunday_school_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db",
                help="Custom filename for the backup (optional)",
            )

        with col2:
            include_timestamp = st.checkbox(
                "Include timestamp in filename",
                value=True,
                help="Automatically add timestamp to prevent overwriting",
            )

        # Create backup button
        if st.button("🔄 Create Backup", type="primary", key="create_backup"):
            with st.spinner("Creating backup..."):
                if include_timestamp and not backup_filename.endswith(".db"):
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    final_filename = f"{backup_filename}_{timestamp}.db"
                else:
                    final_filename = backup_filename

                success, message = self.manager.db.backup_database(final_filename)

                if success:
                    st.success(f"✅ {message}")

                    # Provide download link
                    if os.path.exists(final_filename):
                        with open(final_filename, "rb") as f:
                            backup_data = f.read()

                        st.download_button(
                            label="📥 Download Backup File",
                            data=backup_data,
                            file_name=final_filename,
                            mime="application/x-sqlite3",
                            key="download_backup",
                        )

                    # Show backup file info
                    file_size = os.path.getsize(final_filename) / (1024 * 1024)
                    st.info(
                        f"Backup file created: {final_filename} ({file_size:.2f} MB)"
                    )
                else:
                    st.error(f"❌ {message}")

    def _render_restore_tab(self) -> None:
        """Render database restore interface."""
        st.subheader("Restore Database from Backup")

        st.warning("""
        ⚠️ **Warning: Restoring from backup will replace your current database!**

        - All current data will be lost and replaced with the backup data
        - This action cannot be undone
        - Make sure you have a current backup before proceeding
        """)

        # File upload
        st.write("### Upload Backup File")
        uploaded_file = st.file_uploader(
            "Choose SQLite backup file",
            type=["db", "sqlite", "sqlite3"],
            key="backup_upload",
        )

        if uploaded_file is not None:
            # Validate the uploaded file
            try:
                # Test if it's a valid SQLite database
                temp_path = (
                    f"temp_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                )

                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getvalue())

                # Test the database
                test_conn = sqlite3.connect(temp_path)
                tables = test_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
                test_conn.close()

                table_names = [table[0] for table in tables]
                required_tables = [
                    "users",
                    "students",
                    "courses",
                    "lessons",
                    "student_progress",
                ]
                missing_tables = [
                    table for table in required_tables if table not in table_names
                ]

                if missing_tables:
                    st.error(
                        f"❌ Invalid backup file: Missing required tables - {', '.join(missing_tables)}"
                    )
                    os.remove(temp_path)
                    return

                # Show backup file info
                st.success("✅ Valid backup file detected!")

                st.write("### Backup File Contents")

                # Get table counts from backup
                backup_conn = sqlite3.connect(temp_path)
                backup_counts = {}
                for table in required_tables:
                    count = backup_conn.execute(
                        f"SELECT COUNT(*) FROM {table}"
                    ).fetchone()[0]
                    backup_counts[table] = count
                backup_conn.close()

                backup_df = pd.DataFrame(
                    list(backup_counts.items()), columns=["Table", "Record Count"]
                )
                st.dataframe(backup_df, use_container_width=True)

                # Restore confirmation
                st.write("### Restore Confirmation")
                st.error("🚨 This will permanently replace your current database!")

                # Double confirmation
                col1, col2 = st.columns(2)

                with col1:
                    confirm_text = st.text_input(
                        "Type 'RESTORE' to confirm:",
                        placeholder="RESTORE",
                        key="restore_confirm",
                    )

                with col2:
                    st.write("")
                    st.write("")
                    restore_disabled = confirm_text != "RESTORE"

                    if st.button(
                        "🚀 Restore Database",
                        type="primary",
                        disabled=restore_disabled,
                        key="restore_database",
                    ):
                        with st.spinner("Restoring database..."):
                            success, message = self.manager.db.restore_database(
                                temp_path
                            )

                        # Clean up temp file
                        if os.path.exists(temp_path):
                            os.remove(temp_path)

                        if success:
                            st.success(f"✅ {message}")
                            st.success(
                                "Database restored successfully! The application will refresh."
                            )

                            # Force logout and refresh
                            st.session_state.logged_in = False
                            st.session_state.current_user = None
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")

                if restore_disabled:
                    st.info(
                        "🔒 Type 'RESTORE' in the confirmation box to enable the restore button"
                    )

            except sqlite3.Error as e:
                st.error(f"❌ Invalid SQLite database file: {e}")
                if "temp_path" in locals() and os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception as e:
                st.error(f"❌ Error processing backup file: {e}")
                if "temp_path" in locals() and os.path.exists(temp_path):
                    os.remove(temp_path)
