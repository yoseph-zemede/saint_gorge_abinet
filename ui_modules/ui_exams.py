# ui_exams.py
"""
Exam management UI components for Sunday School Management System
"""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple  # ADDED Tuple import

import pandas as pd
import streamlit as st

from ui_common import BaseUI


class ExamsUI(BaseUI):
    """Exam management functionality."""

    def render_exam_management(self) -> None:
        """Render exam management section."""
        self.render_section_header("📝 Exam Management")

        tab1, tab2, tab3 = st.tabs(
            ["Upcoming Saturday", "Next Saturday", "Mark Results"]
        )

        with tab1:
            self._render_upcoming_saturday_tab()
        with tab2:
            self._render_next_saturday_tab()
        with tab3:
            self._render_mark_results_tab()

    def _render_upcoming_saturday_tab(self) -> None:
        """Render upcoming Saturday exam forecast."""
        next_saturday = self.manager.get_next_saturday()
        ethiopian_saturday = self.manager.get_ethiopian_date(next_saturday)

        st.subheader(f"Upcoming Saturday: {next_saturday.strftime('%Y-%m-%d')}")
        st.info(f"Ethiopian Date: {ethiopian_saturday}")

        eligible_students = self.manager.get_students_for_upcoming_exam()
        self._render_exam_forecast_table(eligible_students, "upcoming_exam_table")

    def _render_next_saturday_tab(self) -> None:
        """Render next Saturday exam forecast."""
        next_saturday = self.manager.get_next_saturday()
        following_saturday = self.manager.get_next_saturday(
            next_saturday + timedelta(days=1)
        )
        ethiopian_saturday = self.manager.get_ethiopian_date(following_saturday)

        st.subheader(f"Next Saturday: {following_saturday.strftime('%Y-%m-%d')}")
        st.info(f"Ethiopian Date: {ethiopian_saturday}")

        eligible_students = self.manager.get_students_for_next_saturday()
        self._render_exam_forecast_table(eligible_students, "next_exam_table")

    def _render_exam_forecast_table(self, students: List[Dict], key: str) -> None:
        """Render exam forecast table."""
        if students:
            exam_data = self._prepare_grouped_exam_data(students)
            exam_df = pd.DataFrame(exam_data)

            if not exam_df.empty:
                st.dataframe(exam_df, use_container_width=True, key=key)

                # Show summary statistics
                total_students = len(exam_df)
                total_exams = sum(len(row["Lessons"].split(", ")) for row in exam_data)

                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total Students", total_students)
                with col2:
                    st.metric("Total Exams", total_exams)
            else:
                st.info("No students eligible for exams")
        else:
            st.info("No students eligible for exams")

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

    def _render_mark_results_tab(self) -> None:
        """Render exam result marking interface."""
        st.subheader("Mark Exam Results")

        # Get students with pending exams
        students_with_exams = self._get_students_with_pending_exams()

        if not students_with_exams:
            st.info("No students with pending exams found")
            return

        # Create selection options
        student_options = {}
        for student in students_with_exams:
            key = f"{student['student_name']} (Course: {student['course_name']}, Lesson: {student['lesson_name']})"
            student_options[key] = student

        selected_student_key = st.selectbox(
            "Select Student and Lesson",
            list(student_options.keys()),
            key="mark_results_select",
        )

        if selected_student_key:
            selected_student = student_options[selected_student_key]
            self._render_exam_marking_form(selected_student)

    def _get_students_with_pending_exams(self) -> List[Dict]:
        """Get students with pending exams."""
        # Simplified version - full implementation would query database
        return []  # Placeholder

    def _render_exam_marking_form(self, student: Dict) -> None:
        """Render exam marking form for a selected student."""
        student_id = student["student_id"]
        lesson_id = student["lesson_id"]
        course_type = student["course_type"]

        # Display student information
        col1, col2 = st.columns(2)

        with col1:
            st.write("**Student Information**")
            st.write(f"Student: {student['student_name']}")
            st.write(f"Course: {student['course_name']} ({course_type})")
            st.write(f"Lesson: {student['lesson_name']}")
            st.write(f"Start Date: {student['start_date']}")
            if student["exam_date"]:
                st.write(f"Scheduled Exam Date: {student['exam_date']}")

        with col2:
            st.write("**Exam Result**")
            exam_result = st.selectbox(
                "Select Result", ["Pass", "Fail", "Not Taken"], key="exam_result_select"
            )

            exam_date = st.date_input(
                "Exam Date", value=datetime.now(), key="exam_date_input"
            )

            notes = st.text_area(
                "Notes (Optional)",
                placeholder="Add any notes about the exam...",
                key="exam_notes",
            )

        if st.button("Save Exam Result", type="primary", key="save_exam_result"):
            success, message = self._save_exam_result(
                student_id, lesson_id, exam_result, exam_date, notes
            )
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    def _save_exam_result(
        self,
        student_id: int,
        lesson_id: int,
        result: str,
        exam_date: datetime,
        notes: str,
    ) -> Tuple[bool, str]:
        """Save exam result."""
        # Simplified implementation
        return True, "Exam result saved successfully"
