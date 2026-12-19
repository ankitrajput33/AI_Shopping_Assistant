
import mysql.connector
import pandas as pd


# --------------------------------
# 1. DATABASE CONNECTION
# --------------------------------

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="shopping_user",
        password="YOUR_NEW_PASSWORD",
        database="ai_shopping_assistant",
        port=3306
    )


# --------------------------------
# 2. GET ALL PRODUCTS
# --------------------------------

def get_products():
    connection = get_connection()

    try:
        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.description,
                c.category_name,
                p.brand,
                p.price,
                p.stock
            FROM products p
            LEFT JOIN categories c
            ON p.category_id = c.category_id
        """

        products = pd.read_sql(query, connection)
        return products

    finally:
        connection.close()


# --------------------------------
# 3. GET CHAT ACTIVITY REPORTS
# --------------------------------

def get_chat_reports():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT
                c.chat_id,
                c.user_id,
                u.name AS customer_name,
                c.user_message,
                c.assistant_response,
                c.created_at
            FROM chat_log c
            LEFT JOIN users u
            ON c.user_id = u.user_id
            ORDER BY c.created_at DESC
        """

        cursor.execute(query)

        return cursor.fetchall()

    except Exception as e:
        print("Chat report error:", e)
        return []

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 4. GET SALES REPORTS
# --------------------------------

def get_sales_report():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Overall Sales Summary
        cursor.execute("""
            SELECT
                COUNT(*) AS total_orders,

                COALESCE(
                    SUM(total_amount), 0
                ) AS total_order_value,

                COALESCE(
                    SUM(
                        CASE
                            WHEN LOWER(order_status)
                            IN ('completed', 'delivered')
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS completed_orders,

                COALESCE(
                    SUM(
                        CASE
                            WHEN LOWER(order_status)
                            IN ('completed', 'delivered')
                            THEN total_amount
                            ELSE 0
                        END
                    ), 0
                ) AS completed_revenue

            FROM orders
        """)

        summary = cursor.fetchone()

        # Order Status Breakdown
        cursor.execute("""
            SELECT
                order_status,
                COUNT(*) AS order_count
            FROM orders
            GROUP BY order_status
        """)

        status_data = cursor.fetchall()

        # Recent Sales Records
        cursor.execute("""
            SELECT
                o.order_id,
                o.user_id,
                u.name AS customer_name,
                o.total_amount,
                o.order_status,
                o.order_date

            FROM orders o

            LEFT JOIN users u
            ON o.user_id = u.user_id

            ORDER BY o.order_date DESC
        """)

        recent_orders = cursor.fetchall()

        return {
            "summary": summary,
            "status_data": status_data,
            "recent_orders": recent_orders
        }

    except Exception as e:
        print("Sales report error:", e)
        return None

    finally:
        cursor.close()
        connection.close()


