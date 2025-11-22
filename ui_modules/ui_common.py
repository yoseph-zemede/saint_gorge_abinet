# ui_common.py
"""
Common UI components and base classes for Sunday School Management System
"""

from typing import Dict, List, Optional, Tuple  # ADDED Tuple import

import streamlit as st

from manager import SundaySchoolManager


class BaseUI:
    """Base class with common UI functionality."""

    def __init__(self, manager: SundaySchoolManager):
        self.manager = manager

    def setup_page_config(self) -> None:
        """Setup Streamlit page configuration."""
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

    def render_main_header(self) -> None:
        """Render the main application header."""
        st.markdown(
            '<div class="main-header">📚 የመናገሻ ገነተ ጽጌ ቤተ-ክርስቲያን አብነት ክፍል</div>',
            unsafe_allow_html=True,
        )

    def render_section_header(self, title: str) -> None:
        """Render a section header."""
        st.markdown(
            f'<div class="section-header">{title}</div>', unsafe_allow_html=True
        )

    def render_info_box(self, message: str) -> None:
        """Render an info box."""
        st.markdown(f'<div class="info-box">{message}</div>', unsafe_allow_html=True)


class NavigationMixin:
    """Mixin for navigation-related functionality."""

    def initialize_session_state(self) -> None:
        """Initialize session state variables."""
        if "logged_in" not in st.session_state:
            st.session_state.logged_in = False
        if "current_user" not in st.session_state:
            st.session_state.current_user = None
        if "selected_menu" not in st.session_state:
            st.session_state.selected_menu = "Dashboard"

    def render_login(self) -> None:
        """Render the login page."""
        self.render_main_header()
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
        """Render sidebar navigation."""
        st.sidebar.title("📚 Navigation")

        # User info
        if st.session_state.current_user:
            self._render_user_info()

        # Ethiopian date
        ethiopian_date = self.manager.get_ethiopian_date()
        st.sidebar.markdown(f"**Ethiopian Date:** {ethiopian_date}")
        st.sidebar.markdown("---")

        # Menu options
        menu_options = self._get_menu_options()
        self._render_navigation_buttons(menu_options)

        # System stats
        self._render_system_stats()

        # Logout
        self._render_logout_button()

        return st.session_state.selected_menu

    def _render_user_info(self) -> None:
        """Render user information in sidebar."""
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
            "Backup & Restore",
        ]

        if (
            st.session_state.current_user
            and st.session_state.current_user.role == "admin"
        ):
            menu_options.append("User Management")

        return menu_options

    def _render_navigation_buttons(self, menu_options: List[str]) -> None:
        """Render navigation buttons."""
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
        """Render logout button."""
        st.sidebar.markdown("---")
        if st.sidebar.button("🚪 Logout", key="logout_btn", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.current_user = None
            st.session_state.selected_menu = "Dashboard"
            st.rerun()


class FormComponentsMixin:
    """Mixin for common form components."""

    def render_course_selection(self, key_suffix: str = "") -> tuple:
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

        if not course_options:
            st.warning("No courses available. Please add courses first.")
            return None, None

        selected_course = st.selectbox(
            "Select Course",
            list(course_options.keys()),
            key=f"course_select_{key_suffix}",
        )
        course_id = course_options[selected_course]

        # Lesson selection - only show lessons for the selected course
        lessons = self.manager.get_lessons_by_course(course_id)
        lesson_options = {"Start from first lesson (Auto)": None}

        if lessons:
            lesson_options.update(
                {f"{name} (Order: {order})": id for id, name, days, order in lessons}
            )

        starting_lesson = st.selectbox(
            "Starting Lesson",
            list(lesson_options.keys()),
            key=f"lesson_select_{key_suffix}",
        )
        starting_lesson_id = lesson_options[starting_lesson]

        return course_id, starting_lesson_id

    def render_dynamic_form(self, form_data: Dict, key_prefix: str) -> Dict:
        """Render a dynamic form that updates based on selection."""
        updated_data = {}

        for field_name, field_config in form_data.items():
            field_type = field_config.get("type", "text")
            current_value = field_config.get("value", "")
            options = field_config.get("options", [])

            if field_type == "text":
                updated_data[field_name] = st.text_input(
                    field_config.get("label", field_name),
                    value=current_value,
                    key=f"{key_prefix}_{field_name}",
                )
            elif field_type == "select":
                index = options.index(current_value) if current_value in options else 0
                updated_data[field_name] = st.selectbox(
                    field_config.get("label", field_name),
                    options=options,
                    index=index,
                    key=f"{key_prefix}_{field_name}",
                )
            elif field_type == "number":
                updated_data[field_name] = st.number_input(
                    field_config.get("label", field_name),
                    value=current_value,
                    min_value=field_config.get("min", 0),
                    max_value=field_config.get("max", 100),
                    key=f"{key_prefix}_{field_name}",
                )

        return updated_data

    def render_confirmation_dialog(
        self, title: str, message: str, confirm_text: str = "Confirm"
    ) -> bool:
        """Render a confirmation dialog."""
        st.warning(message)
        col1, col2 = st.columns(2)

        with col1:
            if st.button(confirm_text, type="primary"):
                return True
        with col2:
            if st.button("Cancel"):
                return False
        return False
