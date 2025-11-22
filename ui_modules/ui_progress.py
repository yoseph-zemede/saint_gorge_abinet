# ui_progress.py
"""
Student progress tracking UI components for Sunday School Management System
"""

from datetime import datetime  # ADDED datetime import
from typing import Dict, List

import pandas as pd
import streamlit as st

from .ui_common import BaseUI


class ProgressUI(BaseUI):
    """Student progress tracking functionality."""

    def render_student_progress(self) -> None:
        """Render enhanced student progress tracking section."""
        self.render_section_header("📈 Student Progress")

        # Get all students
        students = self.manager.get_all_students()

        if students:
            student_options = {
                f"{name} (ID: {id})": id
                for id, name, phone, status, lesson_name, course_name, reg_date, current_lesson_id, current_course_id in students
            }

            selected_student = st.selectbox(
                "Select Student",
                list(student_options.keys()),
                key="progress_student_select",
            )
            student_id = student_options[selected_student]

            # Add tabs for different progress views
            tab1, tab2, tab3 = st.tabs(
                ["Current Progress", "Performance Stats", "Lesson History"]
            )

            with tab1:
                self._render_current_progress_tab(student_id)
            with tab2:
                self._render_performance_stats_tab(student_id)
            with tab3:
                self._render_lesson_history_tab(student_id)
        else:
            st.info("No students found")

    def _render_current_progress_tab(self, student_id: int) -> None:
        """Render current progress information."""
        progress_details = self.manager.get_student_progress_details(student_id)

        if not progress_details:
            st.error("No progress information found for this student.")
            return

        student_info = progress_details["student_info"]
        current_lesson = progress_details["current_lesson"]

        # Display student basic information
        st.subheader("Student Information")
        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Name:** {student_info['name']}")
            st.write(f"**Phone:** {student_info['phone']}")
            st.write(f"**Status:** {student_info['status']}")

        with col2:
            st.write(f"**Course:** {student_info['course_name']}")
            st.write(f"**Course Type:** {student_info['course_type'].title()}")
            if student_info["course_type"] == "multiple":
                st.write(
                    f"**Lessons Per Day:** {student_info.get('lessons_per_day', 1)}"
                )

        if not current_lesson or not current_lesson["name"]:
            st.info("Student has not started any lessons yet.")
            return

        # Current lesson information
        st.subheader("Current Lesson")
        col1, col2 = st.columns(2)

        with col1:
            self._render_current_status(current_lesson, student_info)

        with col2:
            self._render_exam_information(current_lesson)

        # Progress forecast
        self._render_progress_forecast(student_id)

    def _render_current_status(self, current_lesson: Dict, student_info: Dict) -> None:
        """Render current lesson status information."""
        st.write("**Current Status**")
        st.write(f"**Lesson:** {current_lesson['name']}")
        st.write(f"**Lesson Order:** {current_lesson['lesson_order']}")

        if current_lesson["start_date"]:
            eth_start = self.manager.get_ethiopian_date(current_lesson["start_date"])
            st.write(f"**Started:** {current_lesson['start_date']} (Eth: {eth_start})")

        if current_lesson.get("finish_date"):
            if isinstance(current_lesson["finish_date"], str):
                finish_date = current_lesson["finish_date"]
            else:
                finish_date = current_lesson["finish_date"].strftime("%Y-%m-%d")
            eth_finish = self.manager.get_ethiopian_date(current_lesson["finish_date"])
            st.write(f"**Expected Finish:** {finish_date} (Eth: {eth_finish})")

        if student_info["course_type"] == "single":
            st.write(f"**Days Required:** {current_lesson.get('days_required', 'N/A')}")

    def _render_exam_information(self, current_lesson: Dict) -> None:
        """Render exam-related information."""
        st.write("**Exam Information**")

        if current_lesson.get("exam_date"):
            if isinstance(current_lesson["exam_date"], str):
                exam_date = current_lesson["exam_date"]
            else:
                exam_date = current_lesson["exam_date"].strftime("%Y-%m-%d")
            eth_exam = self.manager.get_ethiopian_date(current_lesson["exam_date"])
            st.write(f"**Exam Date:** {exam_date} (Eth: {eth_exam})")

        st.write(f"**Failure Count:** {current_lesson.get('failure_count', 0)}")
        st.write(f"**Skip Count:** {current_lesson.get('skip_count', 0)}")

        if current_lesson.get("exam_result"):
            result_color = "🟢" if current_lesson["exam_result"] == "Pass" else "🔴"
            st.write(f"**Last Result:** {result_color} {current_lesson['exam_result']}")

        # Show warnings if applicable
        if current_lesson.get("failure_count", 0) >= 3:
            st.error(
                f"⚠️ Student has failed this lesson {current_lesson['failure_count']} times!"
            )
        if current_lesson.get("skip_count", 0) >= 2:
            st.warning(
                f"⚠️ Student has skipped exams {current_lesson['skip_count']} times!"
            )

    def _render_progress_forecast(self, student_id: int) -> None:
        """Render student progress forecast."""
        st.subheader("📅 Progress Forecast (Next 4 Weeks)")

        forecast = self.manager.get_student_progress_forecast(student_id, weeks_ahead=4)

        if forecast:
            forecast_data = []
            for event in forecast:
                row = {
                    "Lesson": event["lesson_name"],
                    "Order": event["lesson_order"],
                    "Type": "Current" if event.get("type") == "current" else "Future",
                }

                if event.get("start_date"):
                    if isinstance(event["start_date"], str):
                        row["Start Date"] = event["start_date"]
                    else:
                        row["Start Date"] = event["start_date"].strftime("%Y-%m-%d")
                    row["Ethiopian Start"] = self.manager.get_ethiopian_date(
                        event["start_date"]
                    )

                if event.get("exam_date"):
                    if isinstance(event["exam_date"], str):
                        row["Exam Date"] = event["exam_date"]
                    else:
                        row["Exam Date"] = event["exam_date"].strftime("%Y-%m-%d")
                    row["Ethiopian Exam"] = self.manager.get_ethiopian_date(
                        event["exam_date"]
                    )

                forecast_data.append(row)

            forecast_df = pd.DataFrame(forecast_data)
            st.dataframe(
                forecast_df, use_container_width=True, key="progress_forecast_table"
            )
        else:
            st.info("No upcoming lessons forecasted for the next 4 weeks.")

    def _render_performance_stats_tab(self, student_id: int) -> None:
        """Render student performance statistics."""
        st.subheader("📊 Performance Statistics")

        stats = self.manager.get_student_performance_stats(student_id)

        if stats:
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total Lessons", stats["total_lessons"])
            with col2:
                st.metric("Lessons Passed", stats["passed_lessons"])
            with col3:
                st.metric("Lessons Failed", stats["failed_lessons"])
            with col4:
                st.metric("Current Streak", stats["current_streak"])
        else:
            st.info("No performance statistics available for this student.")

    def _render_lesson_history_tab(self, student_id: int) -> None:
        """Render complete lesson history."""
        st.subheader("📚 Lesson History")

        history = self.manager.get_student_lesson_history(student_id)

        if history:
            # Create DataFrame for display
            history_data = []
            for lesson in history:
                history_data.append(
                    {
                        "Lesson": lesson["lesson_name"],
                        "Course": lesson["course_name"],
                        "Start Date": f"{lesson['start_date']} (Eth: {lesson['ethiopian_start_date']})",
                        "Exam Date": f"{lesson['exam_date']} (Eth: {lesson['ethiopian_exam_date']})"
                        if lesson["exam_date"]
                        else "Not taken",
                        "Result": lesson["exam_result"] or "In Progress",
                        "Order": lesson["lesson_order"],
                    }
                )

            history_df = pd.DataFrame(history_data)
            st.dataframe(history_df, use_container_width=True)
        else:
            st.info("No lesson history found for this student.")
