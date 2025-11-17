# ui.py
"""
Sunday School Management System UI

Main UI class that composes all specialized UI components.
"""

import streamlit as st

from manager import SundaySchoolManager
from ui_modules.ui_backup import BackupUI
from ui_modules.ui_common import BaseUI, NavigationMixin
from ui_modules.ui_courses import CoursesUI
from ui_modules.ui_dashboard import DashboardUI
from ui_modules.ui_exams import ExamsUI
from ui_modules.ui_lessons import LessonsUI
from ui_modules.ui_progress import ProgressUI
from ui_modules.ui_students import StudentsUI
from ui_modules.ui_users import UsersUI


class SundaySchoolUI(BaseUI, NavigationMixin):
    """
    Main UI class for Sunday School Management System.
    Composes specialized UI components for different features.
    """

    def __init__(self) -> None:
        self.manager = SundaySchoolManager()
        self.setup_page_config()
        self.apply_custom_styles()
        self.initialize_session_state()

        # Initialize specialized UI components
        self.dashboard_ui = DashboardUI(self.manager)
        self.students_ui = StudentsUI(self.manager)
        self.courses_ui = CoursesUI(self.manager)
        self.lessons_ui = LessonsUI(self.manager)
        self.exams_ui = ExamsUI(self.manager)
        self.progress_ui = ProgressUI(self.manager)
        self.users_ui = UsersUI(self.manager)
        self.backup_ui = BackupUI(self.manager)

    def run(self) -> None:
        """Main method to run the application."""
        if not st.session_state.logged_in:
            self.render_login()
            return

        self.render_main_header()
        selected_menu = self.render_sidebar()
        self._route_to_section(selected_menu)

    def _route_to_section(self, selected_menu: str) -> None:
        """Route to the appropriate section based on menu selection."""
        routing_map = {
            "Dashboard": self.dashboard_ui.render_dashboard,
            "Students Management": self.students_ui.render_students_management,
            "Courses Management": self.courses_ui.render_courses_management,
            "Lessons Management": self.lessons_ui.render_lessons_management,
            "Exam Management": self.exams_ui.render_exam_management,
            "Student Progress": self.progress_ui.render_student_progress,
            "Reports & Analytics": self.render_reports_analytics,
            "Backup & Restore": self.backup_ui.render_backup_restore,
            "User Management": self.users_ui.render_user_management,
        }

        if selected_menu in routing_map:
            routing_map[selected_menu]()
        else:
            st.error(f"Unknown section: {selected_menu}")

    def render_reports_analytics(self) -> None:
        """Render reports and analytics section."""
        self.render_section_header("📊 Reports & Analytics")
        st.info("Reports and analytics functionality will be implemented in Phase 7")
