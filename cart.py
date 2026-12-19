
from db import get_connection


def place_order(user_id, cart_items):

    if not cart_items:
        return False, "Your cart is empty."

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        total_amount = 0
        verified_items = []

        # Check product stock and current prices
        for item in cart_items:

            cursor.execute(
                """
                SELECT product_id, product_name, price, stock
                FROM products
                WHERE product_id = %s
                FOR UPDATE
                """,
                (item["product_id"],)
            )

            product = cursor.fetchone()

            if not product:
                raise ValueError("A product in your cart no longer exists.")

            quantity = int(item["quantity"])

            if quantity < 1:
                raise ValueError("Invalid product quantity.")

            if product["stock"] < quantity:
                raise ValueError(
                    f"Insufficient stock for {product['product_name']}."
                )

            price = float(product["price"])

            total_amount += price * quantity

            verified_items.append({
                "product_id": product["product_id"],
                "quantity": quantity,
                "price": price
            })

        # Create order
        cursor.execute(
            """
            INSERT INTO orders (user_id, total_amount, order_status)
            VALUES (%s, %s, 'Placed')
            """,
            (user_id, total_amount)
        )

        order_id = cursor.lastrowid

        # Save order items and reduce stock
        for item in verified_items:

            cursor.execute(
                """
                INSERT INTO order_items
                (order_id, product_id, quantity, price)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    order_id,
                    item["product_id"],
                    item["quantity"],
                    item["price"]
                )
            )

            cursor.execute(
                """
                UPDATE products
                SET stock = stock - %s
                WHERE product_id = %s
                """,
                (item["quantity"], item["product_id"])
            )

        connection.commit()

        return True, {
            "order_id": order_id,
            "total_amount": total_amount
        }

    except Exception as error:

        connection.rollback()
        return False, str(error)

    finally:

        cursor.close()
        connection.close()
