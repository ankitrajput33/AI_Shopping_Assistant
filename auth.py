
import bcrypt
from db import get_connection


# --------------------------------
# 1. REGISTER USER
# --------------------------------

def register_user(name, email, password):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Check whether email already exists
        cursor.execute(
            """
            SELECT user_id FROM users
            WHERE email = %s
            """,
            (email,)
        )

        if cursor.fetchone():
            return False, "Email already registered."

        # Securely hash password
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # Insert new customer
        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (%s, %s, %s, 'customer')
            """,
            (name, email, password_hash)
        )

        connection.commit()
        return True, "Registration successful!"

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 2. LOGIN USER
# --------------------------------

def login_user(email, password):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT user_id, name, email,
                   password_hash, role, is_active
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        user = cursor.fetchone()

        # Check whether user exists
        if not user:
            return False, "Invalid email or password."

        # Check account status
        if not user["is_active"]:
            return False, "Your account has been deactivated. Contact the admin."

        # Verify password
        if bcrypt.checkpw(
            password.encode("utf-8"),
            user["password_hash"].encode("utf-8")
        ):
            user.pop("password_hash")
            user.pop("is_active")

            return True, user

        return False, "Invalid email or password."

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 3. UPDATE CUSTOMER PROFILE
# --------------------------------

def update_user_profile(user_id, name, email):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Check whether another user already uses this email
        cursor.execute(
            """
            SELECT user_id FROM users
            WHERE email = %s AND user_id != %s
            """,
            (email, user_id)
        )

        if cursor.fetchone():
            return False, "This email is already registered."

        # Update customer profile
        cursor.execute(
            """
            UPDATE users
            SET name = %s, email = %s
            WHERE user_id = %s AND role = 'customer'
            """,
            (name, email, user_id)
        )

        if cursor.rowcount == 0:
            return False, "Profile not found or no changes made."

        connection.commit()
        return True, "Profile updated successfully!"

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        cursor.close()
        connection.close()
