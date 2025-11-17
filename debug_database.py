# debug_database.py
"""
Debug script to check database and authentication
"""

from database import DatabaseManager


def debug_database():
    print("🔍 Debugging Database...")

    try:
        # Test database connection
        db = DatabaseManager()
        print("✅ Database connection successful")

        # Check if users table exists and has data
        users = db.execute_query("SELECT * FROM users")
        print(f"✅ Users table found with {len(users)} users")

        for user in users:
            print(f"  - User: {user}")

        # Test admin login
        admin_user = db.verify_user("admin", "admin123")
        if admin_user:
            print("✅ Default admin login successful")
            print(f"  - Admin user: {admin_user}")
        else:
            print("❌ Default admin login failed")

        db.close()

    except Exception as e:
        print(f"❌ Database error: {e}")


if __name__ == "__main__":
    debug_database()
