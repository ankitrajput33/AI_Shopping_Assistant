
from db import get_products

products = get_products()

print("MySQL connection successful!")
print(products)