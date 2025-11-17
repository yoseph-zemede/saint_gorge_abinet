# ui_users.py
"""
User management UI components for Sunday School Management System
"""

from typing import List

import pandas as pd
import streamlit as st

from ui_common import BaseUI


class UsersUI(BaseUI):
    """User management functionality."""

    def render_user_management(self) -> None:
        """Render user management section."""
        self.render_section_header("👥 User Management")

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
