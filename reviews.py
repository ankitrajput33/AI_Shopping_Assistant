
import streamlit as st
import pandas as pd

from db import get_connection


# --------------------------------
# 1. ADD PRODUCT REVIEW
# --------------------------------

def add_review(user_id, product_id, rating, review_text):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Validate rating
        if rating < 1 or rating > 5:
            return False, "Rating must be between 1 and 5."

        # Check existing review
        cursor.execute("""
            SELECT review_id
            FROM reviews
            WHERE user_id = %s AND product_id = %s
        """, (user_id, product_id))

        existing_review = cursor.fetchone()

        if existing_review:
            return False, "You have already reviewed this product."

        # Insert review
        cursor.execute("""
            INSERT INTO reviews
            (user_id, product_id, rating, review_text)
            VALUES (%s, %s, %s, %s)
        """, (user_id, product_id, rating, review_text))

        connection.commit()

        return True, "Review submitted successfully!"

    except Exception as e:
        connection.rollback()
        return False, str(e)

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 2. GET PRODUCT REVIEWS
# --------------------------------

def get_product_reviews(product_id):

    connection = get_connection()

    try:
        query = """
            SELECT
                r.review_id,
                r.user_id,
                u.name AS customer_name,
                r.rating,
                r.review_text,
                r.review_date
            FROM reviews r
            JOIN users u
            ON r.user_id = u.user_id
            WHERE r.product_id = %s
            ORDER BY r.review_date DESC
        """

        return pd.read_sql(
            query,
            connection,
            params=(product_id,)
        )

    finally:
        connection.close()


# --------------------------------
# 3. GET PRODUCT AVERAGE RATING
# --------------------------------

def get_product_rating(product_id):

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                AVG(rating) AS average_rating,
                COUNT(*) AS total_reviews
            FROM reviews
            WHERE product_id = %s
        """, (product_id,))

        return cursor.fetchone()

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 4. GET ALL PRODUCT RATINGS
# --------------------------------

def get_all_product_ratings():

    connection = get_connection()

    try:
        query = """
            SELECT
                product_id,
                ROUND(AVG(rating), 1) AS average_rating,
                COUNT(*) AS total_reviews
            FROM reviews
            GROUP BY product_id
        """

        return pd.read_sql(query, connection)

    finally:
        connection.close()
