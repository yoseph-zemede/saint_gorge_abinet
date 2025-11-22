# ui_backup.py
"""
Backup and restore UI components for Sunday School Management System
"""

import os
import sqlite3
from datetime import datetime
from typing import Dict, Tuple  # ADDED Tuple import

import pandas as pd
import streamlit as st

from .ui_common import BaseUI


class BackupUI(BaseUI):
    """Backup and restore functionality."""

    def render_backup_restore(self) -> None:
        """Render backup and restore management section."""
        self.render_section_header("💾 Backup & Restore")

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

        backup_filename = st.text_input(
            "Backup Filename",
            value=f"sunday_school_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db",
            help="Custom filename for the backup (optional)",
        )

        # Create backup button
        if st.button("🔄 Create Backup", type="primary", key="create_backup"):
            with st.spinner("Creating backup..."):
                success, message = self.manager.db.backup_database(backup_filename)

                if success:
                    st.success(f"✅ {message}")

                    # Provide download link
                    if os.path.exists(backup_filename):
                        with open(backup_filename, "rb") as f:
                            backup_data = f.read()

                        st.download_button(
                            label="📥 Download Backup File",
                            data=backup_data,
                            file_name=backup_filename,
                            mime="application/x-sqlite3",
                            key="download_backup",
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
            # Save uploaded file temporarily
            backup_path = f"temp_restore_{uploaded_file.name}"
            with open(backup_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            # Validate backup file
            if self.manager.db._is_valid_sqlite_database(backup_path):
                st.success("✅ Valid backup file detected!")

                # Show backup info
                try:
                    temp_db = sqlite3.connect(backup_path)
                    cursor = temp_db.cursor()

                    tables = [
                        "users",
                        "students",
                        "courses",
                        "lessons",
                        "student_progress",
                    ]
                    backup_stats = {}

                    for table in tables:
                        cursor.execute(f"SELECT COUNT(*) FROM {table}")
                        count = cursor.fetchone()[0]
                        backup_stats[table] = count

                    temp_db.close()

                    st.write("### Backup Contents")
                    stats_df = pd.DataFrame(
                        list(backup_stats.items()), columns=["Table", "Record Count"]
                    )
                    st.dataframe(stats_df, use_container_width=True)

                except Exception as e:
                    st.error(f"Error reading backup file: {e}")

                # Restore confirmation
                st.write("### Restore Confirmation")
                st.error("🚨 This will permanently replace your current database!")

                # Double confirmation
                confirm_text = st.text_input(
                    "Type 'RESTORE' to confirm:",
                    placeholder="RESTORE",
                    key="restore_confirm",
                )

                if st.button(
                    "🚀 Restore Database",
                    type="primary",
                    disabled=(confirm_text != "RESTORE"),
                    key="restore_database",
                ):
                    with st.spinner("Restoring database..."):
                        success, message = self.manager.db.restore_database(backup_path)

                        if success:
                            st.success(f"✅ {message}")
                            st.info("Please refresh the page to see the restored data.")
                        else:
                            st.error(f"❌ {message}")

                    # Clean up temporary file
                    try:
                        os.remove(backup_path)
                    except:
                        pass
            else:
                st.error("❌ Invalid backup file: Not a valid SQLite database")

                # Clean up temporary file
                try:
                    os.remove(backup_path)
                except:
                    pass
