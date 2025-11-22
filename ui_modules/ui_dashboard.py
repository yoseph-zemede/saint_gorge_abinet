# ui_dashboard.py
"""
Dashboard UI components for Sunday School Management System
"""

from datetime import timedelta
from typing import Dict, List

import pandas as pd
import streamlit as st

from .ui_common import BaseUI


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

        notifications = self.manager.get_system_notifications()

        if notifications:
            for notification in notifications:
                if notification["type"] == "failure":
                    st.error(f"❌ {notification['message']}")

                    # Add action buttons for failure notifications
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Student:** {notification['student_name']}")
                    with col2:
                        if st.button(
                            "Mark as Dropout",
                            key=f"dropout_{notification['student_id']}",
                        ):
                            success, message = self.manager.mark_student_dropout(
                                notification["student_id"],
                                f"Failed lesson {notification['lesson_name']} {notification['count']} times",
                            )
                            if success:
                                st.success(f"Student marked as dropped out: {message}")
                                st.rerun()
                            else:
                                st.error(
                                    f"Failed to mark student as dropout: {message}"
                                )

                elif notification["type"] == "skip":
                    st.warning(f"⚠️ {notification['message']}")

                    # Add action buttons for skip notifications
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Student:** {notification['student_name']}")
                    with col2:
                        if st.button(
                            "Mark as Dropout",
                            key=f"dropout_skip_{notification['student_id']}",
                        ):
                            success, message = self.manager.mark_student_dropout(
                                notification["student_id"],
                                f"Skipped {notification['count']} exams",
                            )
                            if success:
                                st.success(f"Student marked as dropped out: {message}")
                                st.rerun()
                            else:
                                st.error(
                                    f"Failed to mark student as dropout: {message}"
                                )
        else:
            st.info("No system notifications at this time.")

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

    def _render_student_distribution_chart(self) -> None:
        """Render student distribution charts."""
        students = self.manager.get_all_students()

        if students:
            # Status distribution
            status_counts = {}
            course_counts = {}

            for student in students:
                status = student[3]  # status is at index 3
                course = student[5] or "No Course"  # course_name is at index 5

                status_counts[status] = status_counts.get(status, 0) + 1
                course_counts[course] = course_counts.get(course, 0) + 1

            col1, col2 = st.columns(2)

            with col1:
                # Status pie chart
                if status_counts:
                    fig = px.pie(
                        values=list(status_counts.values()),
                        names=list(status_counts.keys()),
                        title="Student Status Distribution",
                    )
                    st.plotly_chart(fig, use_container_width=True)

            with col2:
                # Course bar chart
                if course_counts:
                    fig = px.bar(
                        x=list(course_counts.keys()),
                        y=list(course_counts.values()),
                        title="Students per Course",
                        labels={"x": "Course", "y": "Number of Students"},
                    )
                    st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No student data available for analytics")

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
