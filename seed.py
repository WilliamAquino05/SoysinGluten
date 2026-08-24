from database import get_connection, init_database

PRODUCTS = [
    {"name": "Chipanesa", "price": 20000, "unit": "kg"},
    {"name": "Chipa congelada", "price": 18000, "unit": "kg"},
    {"name": "Pan de molde", "price": 9000, "unit": "unidad"},
    {"name": "Sorrentinos", "price": 9000, "unit": "15 unidades"},
    {"name": "Ravioles", "price": 8000, "unit": "500 g"},
    {"name": "Fideos", "price": 7000, "unit": "500 g"},
    {"name": "Medialunas", "price": 18000, "unit": "docena"},
    {"name": "Pastelitos", "price": 12000, "unit": "docena"},
    {"name": "Bizcochuelo", "price": 5000, "unit": "unidad"},
    {"name": "Budín", "price": 5500, "unit": "unidad"},
    {"name": "Empanadas", "price": 17000, "unit": "docena"},
    {"name": "Pizza", "price": 17000, "unit": "unidad"},
    {"name": "Alfajor", "price": 2500, "unit": "unidad"},
    {"name": "Brownie", "price": 6000, "unit": "unidad"},
]


def seed_products():
    """Insert initial products if they do not already exist."""
    connection = get_connection()

    # Check if table already has rows
    try:
        count_row = connection.execute("SELECT COUNT(*) AS cnt FROM products").fetchone()
        existing = int(count_row[0]) if count_row is not None else 0
    except Exception:
        existing = None

    if existing is not None and existing > 0:
        print(f"seed: products table already has {existing} rows; skipping seeding.")
        connection.close()
        return

    errors = []

    for product in PRODUCTS:
        try:
            connection.execute(
                """
                INSERT INTO products (name, price, unit, active)
                VALUES (?, ?, ?, ?)
                """,
                (product["name"], product["price"], product["unit"], 1),
            )
        except Exception as e:
            # Collect errors to show afterwards
            errors.append((product["name"], str(e)))

    try:
        connection.commit()
    except Exception as e:
        errors.append(("commit", str(e)))

    connection.close()

    if errors:
        print("seed: encountered errors while inserting products:")
        for name, err in errors:
            print(f" - {name}: {err}")
    else:
        print("seed: products inserted successfully.")


if __name__ == "__main__":
    init_database()
    seed_products()
    print("Base de datos creada y productos cargados.")
