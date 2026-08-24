import os
from datetime import datetime

from flask import Flask, jsonify, render_template, request
from sqlalchemy import text

from database import get_connection, init_database, DATABASE_URL
from seed import seed_products

app = Flask(__name__)

init_database()
seed_products()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/products", methods=["GET"])
def get_products():
    connection = get_connection()
    result = connection.execute(text(
        """
        SELECT id, name, price, unit
        FROM products
        WHERE active = 1
        ORDER BY id
        """
    ))
    products = [dict(row) for row in result.mappings()]
    connection.close()

    return jsonify(products)


@app.route("/api/sales", methods=["POST"])
def create_sale():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")

    if not product_id:
        return jsonify({"success": False, "message": "Falta el producto."}), 400

    try:
        quantity = float(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Cantidad inválida."}), 400

    if quantity <= 0:
        return jsonify({"success": False, "message": "La cantidad debe ser mayor a cero."}), 400

    connection = get_connection()
    product = connection.execute(
        text(
            """
            SELECT id, name, price, unit
            FROM products
            WHERE id = :product_id AND active = 1
            """
        ),
        {"product_id": product_id},
    ).mappings().first()

    if product is None:
        connection.close()
        return jsonify({"success": False, "message": "Producto no encontrado."}), 404

    unit_price = product["price"]
    total = unit_price * quantity
    sold_at = datetime.now().isoformat(timespec="seconds")

    # Use RETURNING on PostgreSQL to obtain the inserted id; fallback for SQLite
    if DATABASE_URL.startswith("postgres"):
        cursor = connection.execute(
            """
            INSERT INTO sales
            (product_id, quantity, unit_price, total, sold_at)
            VALUES (?, ?, ?, ?, ?)
            RETURNING id
            """,
            (product_id, quantity, unit_price, total, sold_at),
        )
        row = cursor.fetchone()
        sale_id = row[0] if row else None
        connection.close()
    else:
        cursor = connection.execute(
            """
            INSERT INTO sales
            (product_id, quantity, unit_price, total, sold_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (product_id, quantity, unit_price, total, sold_at),
        )

        connection.commit()
        sale_id = cursor.lastrowid
        connection.close()

    return jsonify({
        "success": True,
        "sale_id": sale_id,
        "product": product["name"],
        "quantity": quantity,
        "unit_price": unit_price,
        "total": total,
        "sold_at": sold_at,
    })


@app.route("/api/sales/<int:sale_id>", methods=["DELETE"])
def delete_sale(sale_id):
    """Delete a mistakenly registered sale."""
    connection = get_connection()

    sale = connection.execute(
        text("SELECT id, product_id, quantity, total FROM sales WHERE id = :sale_id"),
        {"sale_id": sale_id},
    ).mappings().first()

    if sale is None:
        connection.close()
        return jsonify({
            "success": False,
            "message": "El pedido/venta no existe o ya fue eliminado.",
        }), 404

    connection.execute("DELETE FROM sales WHERE id = ?", (sale_id,))
    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "Venta eliminada correctamente.",
    })


@app.route("/api/dashboard/today", methods=["GET"])
def today_dashboard():
    connection = get_connection()
    today = datetime.now().strftime("%Y-%m-%d")

    summary = connection.execute(
        text(
            """
            SELECT
                COALESCE(SUM(total), 0) AS total_sales,
                COALESCE(SUM(quantity), 0) AS total_units,
                COUNT(*) AS operations
            FROM sales
            WHERE DATE(sold_at) = :today
            """
        ),
        {"today": today},
    ).mappings().first()

    best_product = connection.execute(
        text(
            """
            SELECT products.name, SUM(sales.quantity) AS quantity
            FROM sales
            INNER JOIN products ON products.id = sales.product_id
            WHERE DATE(sales.sold_at) = :today
            GROUP BY products.id
            ORDER BY quantity DESC
            LIMIT 1
            """
        ),
        {"today": today},
    ).mappings().first()

    connection.close()

    return jsonify({
        "date": today,
        "total_sales": summary["total_sales"] if summary else 0,
        "total_units": summary["total_units"] if summary else 0,
        "operations": summary["operations"] if summary else 0,
        "best_product": best_product["name"] if best_product else None,
    })


@app.route("/api/sales", methods=["GET"])
def get_sales():
    connection = get_connection()

    sales = connection.execute(text(
        """
        SELECT
            sales.id,
            products.name AS product,
            sales.quantity,
            sales.unit_price,
            sales.total,
            sales.sold_at
        FROM sales
        INNER JOIN products ON products.id = sales.product_id
        ORDER BY sales.sold_at DESC
        LIMIT 100
        """
    )).mappings().all()

    connection.close()

    return jsonify([
        {
            "id": sale["id"],
            "product": sale["product"],
            "quantity": sale["quantity"],
            "unit_price": sale["unit_price"],
            "total": sale["total"],
            "sold_at": sale["sold_at"],
        }
        for sale in sales
    ])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
