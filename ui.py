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
            "User Management": self.render_user_management,
        }

        if selected_menu in routing_map:
            routing_map[selected_menu]()
        else:
            st.error(f"Unknown section: {selected_menu}")

    # Placeholder methods for different sections
    def render_dashboard(self) -> None:
        """Render the main dashboard."""
        st.markdown(
            '<div class="section-header">📊 Dashboard</div>', unsafe_allow_html=True
        )
        st.info("Dashboard functionality will be implemented in Phase 3")

    def render_students_management(self) -> None:
        """Render students management section."""
        st.markdown(
            '<div class="section-header">👨‍🎓 Students Management</div>',
            unsafe_allow_html=True,
        )
        st.info("Students management functionality will be implemented in Phase 3")

    def render_courses_management(self) -> None:
        """Render courses management section."""
        st.markdown(
            '<div class="section-header">📚 Courses Management</div>',
            unsafe_allow_html=True,
        )
        st.info("Courses management functionality will be implemented in Phase 3")

    def render_lessons_management(self) -> None:
        """Render lessons management section."""
        st.markdown(
            '<div class="section-header">📖 Lessons Management</div>',
            unsafe_allow_html=True,
        )
        st.info("Lessons management functionality will be implemented in Phase 3")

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
        """Render user management section."""
        st.markdown(
            '<div class="section-header">👥 User Management</div>',
            unsafe_allow_html=True,
        )
        st.info("User management functionality will be implemented in Phase 2")
