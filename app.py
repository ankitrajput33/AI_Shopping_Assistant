
import streamlit as st
import pandas as pd
import re

from db import get_products, get_connection
from auth import register_user, login_user, update_user_profile
from cart import place_order
from orders import get_user_orders, get_order_items
from admin import render_admin_dashboard

from reviews import (
    add_review,
    get_product_reviews,
    get_product_rating,
    get_all_product_ratings
)


# --------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="AI Shopping Assistant",
    page_icon="🛍️",
    layout="wide"
)


# --------------------------------
# 2. SAVE CHAT TO MYSQL
# --------------------------------

def save_chat_message(user_id, user_message, assistant_response):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO chat_log
            (user_id, user_message, assistant_response)
            VALUES (%s, %s, %s)
        """

        cursor.execute(
            query,
            (user_id, user_message, assistant_response)
        )

        connection.commit()
        return True

    except Exception as error:

        if connection:
            connection.rollback()

        print("Chat saving error:", error)
        return False

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# --------------------------------
# 3. LOAD PRODUCTS FROM MYSQL
# --------------------------------

@st.cache_data(ttl=30)
def load_products():
    return get_products()


try:
    products = load_products()

except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()


# --------------------------------
# 4. SESSION STATE
# --------------------------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user" not in st.session_state:
    st.session_state.user = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "cart" not in st.session_state:
    st.session_state.cart = {}


# --------------------------------
# 5. SIDEBAR NAVIGATION
# --------------------------------

st.sidebar.title("🛒 Shopping Menu")

if st.session_state.logged_in:

    st.sidebar.success(
        f"Welcome, {st.session_state.user['name']}!"
    )

    if st.sidebar.button("Logout"):

        st.session_state.logged_in = False
        st.session_state.user = None
        st.session_state.chat_history = []
        st.session_state.cart = {}

        st.rerun()

    pages = [
        "Home",
        "Products",
        "AI Chat Assistant",
        "Product Comparison",
        "Shopping Cart",
        "Order History",
        "Product Reviews"
    ]

    if st.session_state.user.get("role") == "customer":
        pages.append("My Profile")

    if st.session_state.user.get("role") == "admin":
        pages.append("Admin Dashboard")

else:

    pages = [
        "Home",
        "Products",
        "AI Chat Assistant",
        "Product Comparison",
        "Login / Register"
    ]


page = st.sidebar.radio(
    "Choose a section",
    pages
)

st.sidebar.divider()

st.sidebar.metric(
    "Cart Items",
    sum(st.session_state.cart.values())
)


# --------------------------------
# 6. APPLICATION HEADER
# --------------------------------

st.title("🛍️ AI Shopping Assistant")

st.write(
    "Your smart shopping partner. "
    "Find, compare and discover products according to your needs."
)


# --------------------------------
# 7. HOME PAGE
# --------------------------------

if page == "Home":

    st.header("Welcome to Smart Shopping! 👋")

    st.write(
        "Discover products according to your requirements and budget."
    )

    if not products.empty:

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Products", len(products))

        col2.metric(
            "Categories",
            products["category_name"].nunique()
        )

        col3.metric(
            "Brands",
            products["brand"].nunique()
        )

        st.divider()

        st.subheader("⭐ Featured Products")

        st.dataframe(
            products[
                ["product_name", "brand", "category_name", "price", "stock"]
            ],
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No products are currently available.")

    if st.session_state.logged_in:

        st.success(
            f"You are logged in as {st.session_state.user['name']}."
        )

    else:
        st.info("Login or register to access shopping cart features.")


# --------------------------------
# 8. PRODUCT CATALOGUE
# --------------------------------

elif page == "Products":

    st.header("📦 Product Catalogue")

    if products.empty:

        st.warning("No products available.")

    else:

        # Load ratings for all products
        try:

            product_ratings = get_all_product_ratings()

            rating_lookup = {}

            if not product_ratings.empty:

                for _, rating in product_ratings.iterrows():

                    product_id = int(rating["product_id"])

                    average_rating = rating["average_rating"]
                    total_reviews = rating["total_reviews"]

                    if pd.notna(average_rating):

                        rating_lookup[product_id] = {
                            "average_rating": float(average_rating),
                            "total_reviews": int(total_reviews)
                        }

        except Exception as e:

            rating_lookup = {}

            st.error(
                f"Unable to load product ratings: {e}"
            )

        # Search products
        search = st.text_input(
            "Search by product name or brand",
            placeholder="Example: Samsung"
        )

        # Category filter
        categories = ["All"] + sorted(
            products["category_name"].dropna().unique().tolist()
        )

        category = st.selectbox(
            "Select Category",
            categories
        )

        # Budget filter
        budget = st.number_input(
            "Maximum Budget (₹)",
            min_value=0,
            value=50000,
            step=1000
        )

        filtered = products.copy()

        if search.strip():

            filtered = filtered[
                filtered["product_name"].str.contains(
                    search,
                    case=False,
                    na=False
                )
                |
                filtered["brand"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            ]

        if category != "All":

            filtered = filtered[
                filtered["category_name"] == category
            ]

        filtered = filtered[
            filtered["price"] <= budget
        ]

        st.write(f"Found {len(filtered)} products")

        if not filtered.empty:

            for _, product in filtered.iterrows():

                product_id = int(product["product_id"])

                with st.container(border=True):

                    col1, col2 = st.columns([3, 1])

                    with col1:

                        st.subheader(product["product_name"])

                        st.write(product["description"])

                        st.write(
                            f"**Brand:** {product['brand']}"
                        )

                        st.write(
                            f"**Category:** {product['category_name']}"
                        )

                        st.write(
                            f"**Price:** ₹{product['price']:,.2f}"
                        )

                        st.write(
                            f"**Available Stock:** {product['stock']}"
                        )

                        # Display customer rating
                        rating_info = rating_lookup.get(product_id)

                        if rating_info:

                            avg_rating = rating_info["average_rating"]

                            total_reviews = rating_info["total_reviews"]

                            review_word = (
                                "review"
                                if total_reviews == 1
                                else "reviews"
                            )

                            st.markdown(
                                f"**Customer Rating:** "
                                f"⭐ {avg_rating:.1f}/5 "
                                f"({total_reviews} {review_word})"
                            )

                        else:

                            st.write(
                                "**Customer Rating:** No reviews yet"
                            )

                    with col2:

                        if st.button(
                            "➕ Add to Cart",
                            key=f"add_{product_id}",
                            disabled=(
                                not st.session_state.logged_in
                                or product["stock"] <= 0
                            ),
                            width="stretch"
                        ):

                            current_quantity = st.session_state.cart.get(
                                product_id,
                                0
                            )

                            if current_quantity < product["stock"]:

                                st.session_state.cart[product_id] = (
                                    current_quantity + 1
                                )

                                st.toast("Product added to cart!")

                                st.rerun()

                            else:

                                st.warning(
                                    "Maximum available stock reached."
                                )

        else:

            st.warning("No matching products found.")

        if not st.session_state.logged_in:

            st.info("Please login to add products to your cart.")


# --------------------------------
# 9. AI CHAT ASSISTANT
# --------------------------------

elif page == "AI Chat Assistant":

    st.header("🤖 AI Shopping Assistant")

    st.write(
        "Hello! I can help you search, recommend and compare products."
    )

    st.caption("Try: Show me a laptop under 50000")

    if st.button("🗑️ Clear Chat"):

        st.session_state.chat_history = []
        st.rerun()

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):

            st.write(message["content"])

            if "products" in message:

                st.dataframe(
                    message["products"],
                    width="stretch",
                    hide_index=True
                )

    question = st.chat_input(
        "What product are you looking for?"
    )

    if question:

        st.session_state.chat_history.append(
            {
                "role": "user",
                "content": question
            }
        )

        q = question.lower()
        result = products.copy()

        if any(
            word in q
            for word in ["compare", "comparison", "difference"]
        ):
            intent = "compare"

        elif any(
            word in q
            for word in ["recommend", "recommendation", "suggest", "best"]
        ):
            intent = "recommend"

        else:
            intent = "search"

        numbers = re.findall(r"\d+", q)

        if numbers:

            max_price = int(numbers[-1])

            result = result[
                result["price"] <= max_price
            ]

        if "laptop" in q:

            result = result[
                result["category_name"] == "Laptops"
            ]

        elif any(
            word in q
            for word in ["phone", "mobile", "smartphone"]
        ):

            result = result[
                result["category_name"] == "Mobiles"
            ]

        elif any(
            word in q
            for word in ["headphone", "mouse", "accessory"]
        ):

            result = result[
                result["category_name"] == "Accessories"
            ]

        available_brands = products["brand"].dropna().unique()

        for brand in available_brands:

            if brand.lower() in q:

                result = result[
                    result["brand"].str.lower() == brand.lower()
                ]

                break

        if result.empty:

            response = (
                "Sorry, I couldn't find matching products. "
                "Please try another category or budget."
            )

        elif intent == "compare":

            response = (
                "Here are the matching products. "
                "You can compare their brands, prices and stock."
            )

        elif intent == "recommend":

            result = result.sort_values(
                by="price",
                ascending=True
            ).head(5)

            response = (
                "Here are my recommended products "
                "based on your requirements."
            )

        else:

            response = (
                "I found these products matching your requirements."
            )

        display_result = result[
            [
                "product_name",
                "brand",
                "category_name",
                "price",
                "stock"
            ]
        ].head(5)

        current_user_id = None

        if st.session_state.logged_in:
            current_user_id = st.session_state.user["user_id"]

        saved = save_chat_message(
            current_user_id,
            question,
            response
        )

        if not saved:

            st.warning(
                "Your response was generated, but chat history "
                "could not be saved to the database."
            )

        st.session_state.chat_history.append(
            {
                "role": "assistant",
                "content": response,
                "products": display_result
            }
        )

        st.rerun()


# --------------------------------
# 10. PRODUCT COMPARISON
# --------------------------------

elif page == "Product Comparison":

    st.header("⚖️ Product Comparison")

    st.write(
        "Select products to compare their prices, brands and availability."
    )

    if products.empty:

        st.info("No products available for comparison.")

    else:

        product_names = products["product_name"].tolist()

        selected_products = st.multiselect(
            "Select products",
            product_names,
            max_selections=3
        )

        if len(selected_products) >= 2:

            comparison = products[
                products["product_name"].isin(selected_products)
            ]

            st.subheader("Comparison Results")

            st.dataframe(
                comparison[
                    [
                        "product_name",
                        "brand",
                        "category_name",
                        "price",
                        "stock",
                        "description"
                    ]
                ],
                width="stretch",
                hide_index=True
            )

            cheapest = comparison.loc[
                comparison["price"].idxmin()
            ]

            st.success(
                f"Lowest-priced product: {cheapest['product_name']} "
                f"(₹{cheapest['price']:,.2f})"
            )

        else:

            st.info("Please select at least two products to compare.")


# --------------------------------
# 11. SHOPPING CART
# --------------------------------

elif page == "Shopping Cart":

    st.header("🛒 My Shopping Cart")

    if not st.session_state.logged_in:

        st.warning("Please login to access your shopping cart.")

    elif not st.session_state.cart:

        st.info("Your shopping cart is empty.")

    else:

        total_amount = 0
        cart_data = []

        for product_id, quantity in st.session_state.cart.items():

            product = products[
                products["product_id"] == product_id
            ]

            if product.empty:
                continue

            product = product.iloc[0]

            subtotal = float(product["price"]) * quantity
            total_amount += subtotal

            cart_data.append({
                "product_id": product_id,
                "product_name": product["product_name"],
                "price": float(product["price"]),
                "quantity": quantity,
                "subtotal": subtotal,
                "stock": int(product["stock"])
            })

        if not cart_data:

            st.warning("No valid products found in your cart.")

        else:

            st.subheader("Cart Items")

            for item in cart_data:

                with st.container(border=True):

                    col1, col2, col3 = st.columns([3, 2, 1])

                    with col1:

                        st.write(f"**{item['product_name']}**")
                        st.write(f"Price: ₹{item['price']:,.2f}")

                    with col2:

                        st.write(f"Quantity: {item['quantity']}")

                        st.write(
                            f"Subtotal: ₹{item['subtotal']:,.2f}"
                        )

                    with col3:

                        if st.button(
                            "➖",
                            key=f"minus_{item['product_id']}"
                        ):

                            if item["quantity"] <= 1:

                                del st.session_state.cart[
                                    item["product_id"]
                                ]

                            else:

                                st.session_state.cart[
                                    item["product_id"]
                                ] -= 1

                            st.rerun()

                        if st.button(
                            "➕",
                            key=f"plus_{item['product_id']}",
                            disabled=(
                                item["quantity"] >= item["stock"]
                            )
                        ):

                            st.session_state.cart[
                                item["product_id"]
                            ] += 1

                            st.rerun()

                        if st.button(
                            "🗑️ Remove",
                            key=f"remove_{item['product_id']}"
                        ):

                            del st.session_state.cart[
                                item["product_id"]
                            ]

                            st.rerun()

            st.divider()

            st.subheader(
                f"Total Amount: ₹{total_amount:,.2f}"
            )

            if st.button(
                "🛍️ Place Order",
                type="primary",
                width="stretch"
            ):

                order_items = [
                    {
                        "product_id": item["product_id"],
                        "quantity": item["quantity"]
                    }
                    for item in cart_data
                ]

                try:

                    success, result = place_order(
                        st.session_state.user["user_id"],
                        order_items
                    )

                    if success:

                        st.session_state.cart = {}
                        st.cache_data.clear()

                        st.success("🎉 Order placed successfully!")

                        st.write(
                            f"**Order ID:** {result['order_id']}"
                        )

                        st.write(
                            f"**Order Total:** ₹{result['total_amount']:,.2f}"
                        )

                        st.rerun()

                    else:

                        st.error(f"Order failed: {result}")

                except Exception as e:

                    st.error(f"Something went wrong: {e}")


# --------------------------------
# 12. LOGIN AND REGISTRATION
# --------------------------------

elif page == "Login / Register":

    st.header("👤 Customer Account")

    login_tab, register_tab = st.tabs(
        ["Login", "Register"]
    )

    with login_tab:

        st.subheader("Customer Login")

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                width="stretch"
            )

            if login_button:

                if not email.strip() or not password:

                    st.error(
                        "Please enter your email and password."
                    )

                else:

                    try:

                        success, result = login_user(
                            email.strip(),
                            password
                        )

                        if success:

                            st.session_state.logged_in = True
                            st.session_state.user = result

                            st.success("Login successful!")
                            st.rerun()

                        else:

                            st.error(result)

                    except Exception as e:

                        st.error(f"Login error: {e}")

    with register_tab:

        st.subheader("Create New Account")

        with st.form("register_form"):

            name = st.text_input("Full Name")

            email = st.text_input(
                "Email Address",
                key="register_email"
            )

            password = st.text_input(
                "Create Password",
                type="password",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register_button = st.form_submit_button(
                "Create Account",
                width="stretch"
            )

            if register_button:

                if not name.strip() or not email.strip() or not password:

                    st.error("Please fill in all fields.")

                elif password != confirm_password:

                    st.error("Passwords do not match.")

                elif len(password) < 8:

                    st.error(
                        "Password must contain at least 8 characters."
                    )

                else:

                    try:

                        success, message = register_user(
                            name.strip(),
                            email.strip(),
                            password
                        )

                        if success:

                            st.success(message)

                            st.info(
                                "Your account has been created. "
                                "Please open the Login tab to sign in."
                            )

                        else:

                            st.error(message)

                    except Exception as e:

                        st.error(f"Registration error: {e}")


# --------------------------------
# 13. ORDER HISTORY
# --------------------------------

elif page == "Order History":

    st.header("📦 My Order History")

    user_id = st.session_state.user["user_id"]

    try:

        orders = get_user_orders(user_id)

        if not orders:

            st.info("You have not placed any orders yet.")

        else:

            for order in orders:

                with st.expander(
                    f"Order #{order['order_id']} - "
                    f"{order['order_status']}"
                ):

                    st.write(
                        f"**Order Date:** {order['order_date']}"
                    )

                    st.write(
                        f"**Total Amount:** ₹{order['total_amount']}"
                    )

                    st.subheader("Ordered Products")

                    items = get_order_items(order["order_id"])

                    if items:

                        for item in items:

                            st.write(
                                f"- {item['product_name']} | "
                                f"Quantity: {item['quantity']} | "
                                f"Price: ₹{item['price']}"
                            )

                    else:

                        st.info("No products found for this order.")

    except Exception as e:

        st.error(f"Unable to load order history: {e}")


# --------------------------------
# 14. CUSTOMER PROFILE
# --------------------------------

elif page == "My Profile":

    st.header("👤 My Customer Profile")

    if (
        not st.session_state.logged_in
        or st.session_state.user.get("role") != "customer"
    ):

        st.error("Access denied. Please login as a customer.")

    else:

        user = st.session_state.user

        st.subheader("Account Information")

        col1, col2 = st.columns(2)

        col1.metric("Customer ID", user["user_id"])
        col2.metric("Account Type", "Customer")

        st.divider()

        st.subheader("Update Personal Details")

        with st.form("profile_update_form"):

            updated_name = st.text_input(
                "Full Name",
                value=user["name"]
            )

            updated_email = st.text_input(
                "Email Address",
                value=user["email"]
            )

            update_button = st.form_submit_button(
                "💾 Save Changes",
                type="primary",
                width="stretch"
            )

            if update_button:

                if not updated_name.strip() or not updated_email.strip():

                    st.error("Name and email cannot be empty.")

                elif not re.fullmatch(
                    r"[^@\s]+@[^@\s]+\.[^@\s]+",
                    updated_email.strip()
                ):

                    st.error("Please enter a valid email address.")

                else:

                    try:

                        success, message = update_user_profile(
                            user["user_id"],
                            updated_name.strip(),
                            updated_email.strip()
                        )

                        if success:

                            st.session_state.user["name"] = updated_name.strip()
                            st.session_state.user["email"] = updated_email.strip()

                            st.success(message)
                            st.rerun()

                        else:

                            st.error(message)

                    except Exception as e:

                        st.error(f"Unable to update profile: {e}")


# --------------------------------
# 15. PRODUCT REVIEWS AND RATINGS
# --------------------------------

elif page == "Product Reviews":

    st.header("⭐ Product Reviews & Ratings")

    st.write(
        "Share your experience and help other customers "
        "choose the right products."
    )

    if products.empty:

        st.warning("No products available.")

    else:

        product_options = {
            f"{row['product_name']} - {row['brand']} "
            f"(ID: {int(row['product_id'])})": int(row['product_id'])
            for _, row in products.iterrows()
        }

        selected_product_name = st.selectbox(
            "Select a Product",
            list(product_options.keys()),
            key="review_product_select"
        )

        selected_product_id = product_options[selected_product_name]

        rating_data = get_product_rating(selected_product_id)

        average_rating = rating_data["average_rating"] or 0
        total_reviews = rating_data["total_reviews"] or 0

        col1, col2 = st.columns(2)

        col1.metric(
            "Average Rating",
            f"⭐ {float(average_rating):.1f}/5"
        )

        col2.metric(
            "Total Reviews",
            int(total_reviews)
        )

        st.divider()

        st.subheader("✍️ Write a Review")

        if not st.session_state.logged_in:

            st.info("Please login to submit a product review.")

        elif st.session_state.user.get("role") != "customer":

            st.info("Only customer accounts can submit product reviews.")

        else:

            with st.form("product_review_form"):

                selected_rating = st.select_slider(
                    "Your Rating",
                    options=[1, 2, 3, 4, 5],
                    value=5,
                    format_func=lambda x: "⭐" * x
                )

                review_text = st.text_area(
                    "Write Your Experience",
                    placeholder="Tell us about this product...",
                    max_chars=1000
                )

                submit_review = st.form_submit_button(
                    "Submit Review",
                    type="primary",
                    width="stretch"
                )

                if submit_review:

                    try:

                        success, message = add_review(
                            st.session_state.user["user_id"],
                            selected_product_id,
                            selected_rating,
                            review_text.strip()
                        )

                        if success:

                            st.success(message)
                            st.rerun()

                        else:

                            st.error(message)

                    except Exception as e:

                        st.error(f"Unable to submit review: {e}")

        st.divider()

        st.subheader("💬 Customer Feedback")

        try:

            review_data = get_product_reviews(selected_product_id)

            if review_data.empty:

                st.info(
                    "No reviews yet. Be the first to review this product!"
                )

            else:

                for _, review in review_data.iterrows():

                    with st.container(border=True):

                        st.write(
                            f"**{review['customer_name']}**"
                        )

                        st.write(
                            "⭐" * int(review["rating"])
                            + " "
                            + f"({int(review['rating'])}/5)"
                        )

                        if review["review_text"]:

                            st.write(review["review_text"])

                        st.caption(
                            f"Reviewed on: {review['review_date']}"
                        )

        except Exception as e:

            st.error(f"Unable to load product reviews: {e}")


# --------------------------------
# 16. ADMIN DASHBOARD
# --------------------------------

elif page == "Admin Dashboard":

    if (
        st.session_state.logged_in
        and st.session_state.user.get("role") == "admin"
    ):

        render_admin_dashboard()

    else:

        st.error(
            "Access denied! Admin privileges required."
        )


# --------------------------------
# 17. FOOTER
# --------------------------------

st.divider()

st.caption(
    "AI Shopping Assistant | Internship Project | "
    "Powered by Python, Streamlit and MySQL"
)
