# ui_users.py
"""
User management UI components for Sunday School Management System
"""

from typing import List, Tuple

import pandas as pd
import streamlit as st

from .ui_common import BaseUI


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
        """Render user management interface for deletion and editing."""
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
            f"{user.username} (Role: {user.role})": user for user in other_users
        }

        selected_user_key = st.selectbox(
            "Select User to Manage", list(user_options.keys()), key="manage_user_select"
        )

        selected_user = user_options[selected_user_key]

        # Display user info and provide edit options
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("User Information")
            st.write(f"**Username:** {selected_user.username}")
            st.write(f"**Role:** {selected_user.role}")
            st.write(f"**Created:** {selected_user.created_date}")
            st.write(f"**Last Login:** {selected_user.last_login or 'Never'}")

        with col2:
            st.subheader("Actions")

            # Role update
            new_role = st.selectbox(
                "Update Role",
                ["admin", "manager"],
                index=0 if selected_user.role == "admin" else 1,
                key=f"update_role_{selected_user.id}",
            )

            if st.button("Update Role", key=f"update_role_btn_{selected_user.id}"):
                success, message = self._update_user_role(selected_user.id, new_role)
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

            # Password reset
            st.subheader("Reset Password")
            new_password = st.text_input(
                "New Password", type="password", key=f"new_password_{selected_user.id}"
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                key=f"confirm_password_{selected_user.id}",
            )

            if st.button("Reset Password", key=f"reset_pwd_btn_{selected_user.id}"):
                if new_password and confirm_password:
                    if new_password == confirm_password:
                        success, message = self._reset_user_password(
                            selected_user.id, new_password
                        )
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                    else:
                        st.error("Passwords do not match")
                else:
                    st.error("Please enter and confirm new password")

            # Delete user section
            st.warning("⚠️ Danger Zone")
            if st.button(
                "Delete User", type="secondary", key=f"delete_user_{selected_user.id}"
            ):
                success, message = self.manager.delete_user(selected_user.id)
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    def _update_user_role(self, user_id: int, new_role: str) -> Tuple[bool, str]:
        """Update user role."""
        return self.manager.db.execute_update(
            "UPDATE users SET role = ? WHERE id = ?", (new_role, user_id)
        )

    def _reset_user_password(self, user_id: int, new_password: str) -> Tuple[bool, str]:
        """Reset user password."""
        if len(new_password) < 6:
            return False, "Password must be at least 6 characters long"

        password_hash = self.manager.db._hash_password(new_password)
        return self.manager.db.execute_update(
            "UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id)
        )
