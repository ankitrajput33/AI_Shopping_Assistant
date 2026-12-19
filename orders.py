
from db import get_connection


def get_user_orders(user_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT order_id, total_amount, order_status, order_date
            FROM orders
            WHERE user_id = %s
            ORDER BY order_date DESC
        """

        cursor.execute(query, (user_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_order_items(order_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT
                p.product_name,
                oi.quantity,
                oi.price
            FROM order_items oi
            JOIN products p
                ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
        """

        cursor.execute(query, (order_id,))
        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()
