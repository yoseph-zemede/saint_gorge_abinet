# ui_dashboard.py
"""
Dashboard UI components for Sunday School Management System
"""

from datetime import timedelta
from typing import Dict, List

import pandas as pd
import streamlit as st

from ui_common import BaseUI


class DashboardUI(BaseUI):
    """Dashboard rendering functionality."""

    def render_dashboard(self) -> None:
        """Render the main dashboard."""
        self.render_section_header("📊 Dashboard")

        # Ethiopian date
        ethiopian_date = self.manager.get_ethiopian_date()
        st.info(f"**Today's Ethiopian Date:** {ethiopian_date}")

        # Welcome message
        if st.session_state.current_user:
            st.success(
                f"Welcome, **{st.session_state.current_user.username}**! "
                f"Role: **{st.session_state.current_user.role}**"
            )

        # Statistics cards
        self._render_statistics_cards()

        # Notifications
        self._render_notifications()

        # Upcoming exams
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
        st.subheader("🚨 Notifications")
        st.info("Notification system will be implemented in Phase 6")

    def _render_upcoming_exams(self) -> None:
        """Render upcoming exams forecast."""
        st.subheader("📅 Upcoming Exams Forecast")

        # Next Saturday
        next_saturday = self.manager.get_next_saturday()
        ethiopian_saturday = self.manager.get_ethiopian_date(next_saturday)

        col1, col2 = st.columns(2)
        with col1:
            st.info(
                f"**Upcoming Saturday:** {next_saturday.strftime('%Y-%m-%d')}\n"
                f"**Ethiopian:** {ethiopian_saturday}"
            )

        # Following Saturday
        following_saturday = self.manager.get_next_saturday(
            next_saturday + timedelta(days=1)
        )
        ethiopian_following = self.manager.get_ethiopian_date(following_saturday)

        with col2:
            st.info(
                f"**Next Saturday:** {following_saturday.strftime('%Y-%m-%d')}\n"
                f"**Ethiopian:** {ethiopian_following}"
            )

        # Upcoming Saturday exams
        self._render_exam_forecast(
            "Upcoming Saturday", self.manager.get_students_for_upcoming_exam()
        )

        # Next Saturday exams
        self._render_exam_forecast(
            "Next Saturday", self.manager.get_students_for_next_saturday()
        )

    def _render_exam_forecast(self, title: str, students: List[Dict]) -> None:
        """Render exam forecast for a specific date."""
        if students:
            exam_data = self._prepare_grouped_exam_data(students)
            exam_df = pd.DataFrame(exam_data)

            if not exam_df.empty:
                total_students = len(exam_df)
                total_exams = sum(len(row["Lessons"].split(", ")) for row in exam_data)

                st.success(
                    f"**{title}:** {total_students} students, {total_exams} exams"
                )

                with st.expander(f"View {title} Exams"):
                    st.dataframe(exam_df, use_container_width=True)
            else:
                st.write(f"No students eligible for exams on the {title}")
        else:
            st.write(f"No students eligible for exams on the {title}")

    def _prepare_grouped_exam_data(self, students: List[Dict]) -> List[Dict]:
        """Prepare grouped exam data for multiple courses."""
        grouped_data = {}

        for student in students:
            key = (
                student["student_id"],
                student["name"],
                student["phone"],
                student["course_name"],
                student["exam_date"].strftime("%Y-%m-%d"),
            )

            if key not in grouped_data:
                grouped_data[key] = {
                    "student_name": student["name"],
                    "phone_number": student["phone"],
                    "course_name": student["course_name"],
                    "exam_date": student["exam_date"],
                    "lessons": [],
                }

            grouped_data[key]["lessons"].append(student["lesson_name"])

        # Create final data structure
        exam_data = []
        for key, data in grouped_data.items():
            exam_data.append(
                {
                    "Student Name": data["student_name"],
                    "Phone Number": data["phone_number"],
                    "Course Name": data["course_name"],
                    "Lessons": ", ".join(data["lessons"]),
                    "Exam Date": self.manager.get_ethiopian_date(data["exam_date"]),
                }
            )

        return exam_data
