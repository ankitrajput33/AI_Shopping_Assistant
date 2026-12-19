
import streamlit as st
import pandas as pd

from db import get_connection, get_chat_reports, get_sales_report


# --------------------------------
# 1. DATABASE FUNCTIONS
# --------------------------------

def get_categories():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT category_id, category_name FROM categories ORDER BY category_name"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def get_admin_products():
    connection = get_connection()
    try:
        query = """
            SELECT
                p.product_id, p.product_name, p.description,
                p.category_id, c.category_name, p.brand,
                p.price, p.stock
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.category_id
            ORDER BY p.product_id DESC
        """
        return pd.read_sql(query, connection)
    finally:
        connection.close()


# --------------------------------
# 2. ADD PRODUCT
# --------------------------------

def add_product(name, description, category_id, brand, price, stock):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        check_query = """
            SELECT product_id FROM products
            WHERE LOWER(TRIM(product_name)) = LOWER(TRIM(%s))
            AND LOWER(TRIM(brand)) = LOWER(TRIM(%s))
            AND category_id = %s
        """
        cursor.execute(check_query, (name, brand, category_id))

        if cursor.fetchone():
            return False, "This product already exists! Please check Manage Products."

        query = """
            INSERT INTO products
            (product_name, description, category_id, brand, price, stock)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (name, description, category_id, brand, price, stock))
        connection.commit()
        return True, "Product added successfully!"
    except Exception as error:
        connection.rollback()
        return False, str(error)
    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 3. UPDATE PRODUCT
# --------------------------------

def update_product(product_id, name, description, category_id,
                   brand, price, stock):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        query = """
            UPDATE products
            SET product_name = %s, description = %s,
                category_id = %s, brand = %s,
                price = %s, stock = %s
            WHERE product_id = %s
        """
        cursor.execute(
            query,
            (name, description, category_id, brand, price, stock, product_id)
        )
        connection.commit()
        return True, "Product updated successfully!"
    except Exception as error:
        connection.rollback()
        return False, str(error)
    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 4. DELETE PRODUCT
# --------------------------------

def delete_product(product_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM products WHERE product_id = %s",
            (product_id,)
        )
        connection.commit()
        return True, "Product deleted successfully!"
    except Exception as error:
        connection.rollback()
        return False, (
            "Could not delete this product. It may be linked "
            "to an existing order or review. " + str(error)
        )
    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 5. GET CUSTOMERS
# --------------------------------

def get_customers():
    connection = get_connection()
    try:
        query = """
            SELECT user_id, name, email, created_at, is_active
            FROM users
            WHERE role = 'customer'
            ORDER BY user_id DESC
        """
        return pd.read_sql(query, connection)
    finally:
        connection.close()


# --------------------------------
# 6. CUSTOMER ACCOUNT STATUS
# --------------------------------

def update_customer_status(user_id, is_active):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE users
            SET is_active = %s
            WHERE user_id = %s AND role = 'customer'
            """,
            (is_active, user_id)
        )
        connection.commit()

        if cursor.rowcount == 0:
            return False, "Customer account not found."

        if is_active:
            return True, "Customer account activated successfully!"

        return True, "Customer account deactivated successfully!"
    except Exception as error:
        connection.rollback()
        return False, str(error)
    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 7. GET ALL ORDERS
# --------------------------------

def get_all_orders():
    connection = get_connection()
    try:
        query = """
            SELECT
                o.order_id,
                u.name AS customer_name,
                u.email,
                o.total_amount,
                o.order_status,
                o.order_date
            FROM orders o
            JOIN users u ON o.user_id = u.user_id
            ORDER BY o.order_date DESC
        """
        return pd.read_sql(query, connection)
    finally:
        connection.close()


# --------------------------------
# 8. UPDATE ORDER STATUS
# --------------------------------

def update_order_status(order_id, status):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE orders
            SET order_status = %s
            WHERE order_id = %s
            """,
            (status, order_id)
        )
        connection.commit()
        return True, "Order status updated successfully!"
    except Exception as error:
        connection.rollback()
        return False, str(error)
    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 9. GET CUSTOMER REVIEWS
# --------------------------------

def get_all_reviews():
    connection = get_connection()
    try:
        query = """
            SELECT
                r.review_id,
                u.name AS customer_name,
                u.email,
                p.product_name,
                p.brand,
                r.rating,
                r.review_text,
                r.review_date
            FROM reviews r
            JOIN users u ON r.user_id = u.user_id
            JOIN products p ON r.product_id = p.product_id
            ORDER BY r.review_date DESC
        """
        return pd.read_sql(query, connection)
    finally:
        connection.close()


# --------------------------------
# 10. ADMIN DASHBOARD
# --------------------------------

def render_admin_dashboard():

    st.header("🛠️ Admin Dashboard")
    st.write("Manage products, customers, orders and business reports.")

    try:
        products = get_admin_products()
        customers = get_customers()
        orders = get_all_orders()
        categories = get_categories()
        chat_reports = get_chat_reports()
        reviews = get_all_reviews()

    except Exception as error:
        st.error(f"Unable to load admin data: {error}")
        return

    # Dashboard statistics

    st.subheader("📊 Dashboard Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Products", len(products))
    col2.metric("Total Customers", len(customers))
    col3.metric("Total Orders", len(orders))

    revenue = (
        pd.to_numeric(orders["total_amount"]).sum()
        if not orders.empty else 0
    )
    col4.metric("Order Value", f"₹{revenue:,.2f}")

    st.divider()

    # --------------------------------
    # ADMIN TABS
    # --------------------------------

    tabs = st.tabs([
        "📊 Overview",
        "➕ Add Product",
        "📦 Manage Products",
        "👥 Customers",
        "🛒 Manage Orders",
        "💬 Chat Reports",
        "📈 Sales Reports",
        "⭐ Customer Reviews"
    ])

    # TAB 1: OVERVIEW

    with tabs[0]:
        st.subheader("Recent Products")

        if products.empty:
            st.info("No products available.")
        else:
            st.dataframe(
                products[
                    ["product_id", "product_name", "brand",
                     "category_name", "price", "stock"]
                ],
                width="stretch",
                hide_index=True
            )

        st.subheader("Recent Orders")

        if orders.empty:
            st.info("No customer orders available.")
        else:
            st.dataframe(
                orders.head(10),
                width="stretch",
                hide_index=True
            )

    # TAB 2: ADD PRODUCT

    with tabs[1]:
        st.subheader("➕ Add New Product")

        if not categories:
            st.warning("No categories found. Add a category in the database first.")
        else:
            category_options = {
                item["category_name"]: item["category_id"]
                for item in categories
            }

            with st.form("add_product_form"):
                product_name = st.text_input("Product Name")
                description = st.text_area("Product Description")
                brand = st.text_input("Brand")

                category_name = st.selectbox(
                    "Category", list(category_options.keys())
                )

                price = st.number_input(
                    "Price (₹)", min_value=0.0,
                    value=1000.0, step=100.0
                )

                stock = st.number_input(
                    "Available Stock", min_value=0,
                    value=10, step=1
                )

                submit = st.form_submit_button(
                    "Add Product", width="stretch"
                )

                if submit:
                    if not product_name.strip() or not brand.strip():
                        st.error("Please enter product name and brand.")
                    else:
                        success, message = add_product(
                            product_name.strip(),
                            description.strip(),
                            category_options[category_name],
                            brand.strip(),
                            price,
                            stock
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

    # TAB 3: MANAGE PRODUCTS

    with tabs[2]:
        st.subheader("📦 Manage Existing Products")

        if products.empty:
            st.info("No products available.")
        else:
            st.dataframe(
                products[
                    ["product_id", "product_name", "brand",
                     "category_name", "price", "stock"]
                ],
                width="stretch",
                hide_index=True
            )

            product_ids = products["product_id"].tolist()

            selected_id = st.selectbox(
                "Select Product to Edit or Delete",
                product_ids,
                format_func=lambda x: (
                    f"ID {x} - "
                    f"{products.loc[products['product_id'] == x, 'product_name'].iloc[0]}"
                )
            )

            selected = products[
                products["product_id"] == selected_id
            ].iloc[0]

            category_options = {
                item["category_name"]: item["category_id"]
                for item in categories
            }
            category_names = list(category_options.keys())
            current_category = selected["category_name"]

            with st.form("edit_product_form"):
                edit_name = st.text_input(
                    "Product Name", value=selected["product_name"]
                )
                edit_description = st.text_area(
                    "Description", value=selected["description"] or ""
                )
                edit_brand = st.text_input(
                    "Brand", value=selected["brand"] or ""
                )

                default_index = (
                    category_names.index(current_category)
                    if current_category in category_names else 0
                )

                edit_category = st.selectbox(
                    "Category", category_names, index=default_index
                )

                edit_price = st.number_input(
                    "Price (₹)", min_value=0.0,
                    value=float(selected["price"]), step=100.0
                )
                edit_stock = st.number_input(
                    "Stock", min_value=0,
                    value=int(selected["stock"]), step=1
                )

                update_button = st.form_submit_button(
                    "Update Product", width="stretch"
                )

                if update_button:
                    if not edit_name.strip() or not edit_brand.strip():
                        st.error("Product name and brand are required.")
                    else:
                        success, message = update_product(
                            int(selected_id),
                            edit_name.strip(),
                            edit_description.strip(),
                            category_options[edit_category],
                            edit_brand.strip(),
                            edit_price,
                            edit_stock
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

            st.divider()
            st.subheader("🗑️ Delete Product")

            confirm_delete = st.checkbox(
                f"I confirm deletion of product ID {selected_id}"
            )

            if st.button(
                "Delete Selected Product",
                type="secondary",
                disabled=not confirm_delete
            ):
                success, message = delete_product(int(selected_id))

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    # TAB 4: CUSTOMER MANAGEMENT

    with tabs[3]:
        st.subheader("👥 Customer Management")

        if customers.empty:
            st.info("No customer accounts found.")
        else:
            display_customers = customers.copy()

            display_customers["Account Status"] = (
                display_customers["is_active"].map({
                    1: "Active",
                    0: "Deactivated",
                    True: "Active",
                    False: "Deactivated"
                })
            )

            st.dataframe(
                display_customers[
                    ["user_id", "name", "email",
                     "created_at", "Account Status"]
                ],
                width="stretch",
                hide_index=True
            )

            st.divider()
            st.subheader("Activate / Deactivate Customer")

            selected_customer = st.selectbox(
                "Select Customer",
                customers["user_id"].tolist(),
                format_func=lambda x: (
                    f"{customers.loc[customers['user_id'] == x, 'name'].iloc[0]}"
                    f" (ID: {x})"
                )
            )

            customer = customers[
                customers["user_id"] == selected_customer
            ].iloc[0]

            if bool(customer["is_active"]):
                st.success("Account Status: Active")

                if st.button("Deactivate Customer"):
                    success, message = update_customer_status(
                        int(selected_customer), False
                    )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
            else:
                st.warning("Account Status: Deactivated")

                if st.button("Activate Customer"):
                    success, message = update_customer_status(
                        int(selected_customer), True
                    )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

    # TAB 5: MANAGE ORDERS

    with tabs[4]:
        st.subheader("🛒 Customer Orders")

        if orders.empty:
            st.info("No orders have been placed yet.")
        else:
            st.dataframe(orders, width="stretch", hide_index=True)

            order_ids = orders["order_id"].tolist()
            selected_order = st.selectbox("Select Order", order_ids)

            current_status = orders.loc[
                orders["order_id"] == selected_order,
                "order_status"
            ].iloc[0]

            status_options = [
                "Placed", "Processing", "Shipped",
                "Delivered", "Cancelled"
            ]

            status_index = (
                status_options.index(current_status)
                if current_status in status_options else 0
            )

            new_status = st.selectbox(
                "Update Order Status",
                status_options,
                index=status_index
            )

            if st.button("Update Order Status"):
                success, message = update_order_status(
                    int(selected_order), new_status
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    # TAB 6: CHAT ACTIVITY REPORTS

    with tabs[5]:
        st.subheader("💬 Chat Activity Reports")

        if not chat_reports:
            st.info("No chat activity found.")
        else:
            chat_df = pd.DataFrame(chat_reports)

            total_chats = len(chat_df)
            total_customers = (
                chat_df["user_id"].nunique()
                if "user_id" in chat_df.columns else 0
            )

            col1, col2 = st.columns(2)
            col1.metric("Total Chat Queries", total_chats)
            col2.metric("Customers Participated", total_customers)

            st.divider()
            st.subheader("Recent Customer Conversations")

            st.dataframe(
                chat_df, width="stretch", hide_index=True
            )

            csv_data = chat_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                label="📥 Download Chat Report",
                data=csv_data,
                file_name="chat_activity_report.csv",
                mime="text/csv"
            )

    # TAB 7: SALES REPORTS

    with tabs[6]:
        st.subheader("📈 Sales Reports")

        try:
            sales_data = get_sales_report()

            if sales_data is None:
                st.error("Unable to load sales reports.")
            else:
                summary = sales_data["summary"]
                status_data = sales_data["status_data"]
                recent_orders = sales_data["recent_orders"]

                st.subheader("💰 Sales Overview")

                col1, col2 = st.columns(2)
                col1.metric(
                    "Total Orders",
                    int(summary["total_orders"] or 0)
                )
                col2.metric(
                    "Total Order Value",
                    f"₹{float(summary['total_order_value'] or 0):,.2f}"
                )

                col3, col4 = st.columns(2)
                col3.metric(
                    "Completed Orders",
                    int(summary["completed_orders"] or 0)
                )
                col4.metric(
                    "Completed Revenue",
                    f"₹{float(summary['completed_revenue'] or 0):,.2f}"
                )

                st.divider()
                st.subheader("📊 Order Status Breakdown")

                if status_data:
                    status_df = pd.DataFrame(status_data)
                    st.dataframe(
                        status_df, width="stretch", hide_index=True
                    )
                    chart_df = status_df.set_index("order_status")
                    st.bar_chart(chart_df["order_count"])
                else:
                    st.info("No order status data available.")

                st.divider()
                st.subheader("🧾 Recent Sales Records")

                if recent_orders:
                    sales_df = pd.DataFrame(recent_orders)
                    st.dataframe(
                        sales_df, width="stretch", hide_index=True
                    )

                    csv_data = sales_df.to_csv(
                        index=False
                    ).encode("utf-8")

                    st.download_button(
                        label="📥 Download Sales Report",
                        data=csv_data,
                        file_name="sales_report.csv",
                        mime="text/csv"
                    )
                else:
                    st.info("No sales records available.")

        except Exception as error:
            st.error(f"Sales report error: {error}")

    # TAB 8: CUSTOMER REVIEWS

    with tabs[7]:
        st.subheader("⭐ Customer Reviews Report")

        if reviews.empty:
            st.info("No customer reviews available yet.")
        else:
            # Review statistics

            total_reviews = len(reviews)
            average_rating = reviews["rating"].mean()

            col1, col2 = st.columns(2)

            col1.metric("Total Reviews", total_reviews)
            col2.metric(
                "Average Rating",
                f"⭐ {average_rating:.2f}/5"
            )

            st.divider()

            # Rating breakdown

            st.subheader("📊 Rating Breakdown")

            rating_counts = (
                reviews["rating"]
                .value_counts()
                .reindex([5, 4, 3, 2, 1], fill_value=0)
                .sort_index(ascending=False)
            )

            rating_df = pd.DataFrame({
                "Rating": [f"{i} Stars" for i in rating_counts.index],
                "Number of Reviews": rating_counts.values
            })

            st.dataframe(
                rating_df,
                width="stretch",
                hide_index=True
            )

            st.bar_chart(
                rating_df.set_index("Rating")
            )

            st.divider()

            # Product-wise reviews

            st.subheader("📱 Product-wise Reviews")

            product_summary = (
                reviews.groupby("product_name")
                .agg(
                    total_reviews=("review_id", "count"),
                    average_rating=("rating", "mean")
                )
                .reset_index()
            )

            product_summary["average_rating"] = (
                product_summary["average_rating"].round(2)
            )

            st.dataframe(
                product_summary,
                width="stretch",
                hide_index=True
            )

            st.divider()

            # All customer reviews

            st.subheader("💬 All Customer Feedback")

            st.dataframe(
                reviews,
                width="stretch",
                hide_index=True
            )

            # CSV download

            csv_data = reviews.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="📥 Download Customer Reviews",
                data=csv_data,
                file_name="customer_reviews_report.csv",
                mime="text/csv"
            )
