const productsContainer = document.getElementById("productsContainer");
const salesContainer = document.getElementById("salesContainer");
const totalSales = document.getElementById("totalSales");
const totalUnits = document.getElementById("totalUnits");
const operations = document.getElementById("operations");
const bestProduct = document.getElementById("bestProduct");
const notification = document.getElementById("notification");

function formatCurrency(value) {
    return new Intl.NumberFormat("es-AR", {
        style: "currency",
        currency: "ARS",
        maximumFractionDigits: 0
    }).format(value);
}

async function loadProducts() {
    try {
        const response = await fetch("/api/products");
        const products = await response.json();
        productsContainer.innerHTML = "";

        products.forEach(product => {
            const button = document.createElement("button");
            button.className = "product-button";
            button.innerHTML = `
                <span class="product-name">${product.name}</span>
                <span class="product-price">${formatCurrency(product.price)}</span>
                <span class="product-unit">${product.unit}</span>
            `;

            button.addEventListener("click", () => registerSale(product.id));
            productsContainer.appendChild(button);
        });
    } catch (error) {
        console.error(error);
        productsContainer.innerHTML =
            '<div class="loading">No se pudieron cargar los productos.</div>';
    }
}

async function registerSale(productId) {
    try {
        const response = await fetch("/api/sales", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({product_id: productId, quantity: 1})
        });

        const result = await response.json();

        if (!result.success) {
            showNotification(result.message);
            return;
        }

        showNotification(`${result.product} registrado`);
        await Promise.all([loadDashboard(), loadSales()]);
    } catch (error) {
        console.error(error);
        showNotification("No se pudo registrar la venta.");
    }
}

async function deleteSale(saleId, productName) {
    const confirmed = confirm(
        `¿Eliminar la venta de "${productName}"?\n\nEsta acción quitará la operación del registro y actualizará el resumen del día.`
    );

    if (!confirmed) return;

    try {
        const response = await fetch(`/api/sales/${saleId}`, {
            method: "DELETE"
        });

        const result = await response.json();

        if (!result.success) {
            showNotification(result.message);
            return;
        }

        showNotification("Venta eliminada correctamente.");
        await Promise.all([loadDashboard(), loadSales()]);
    } catch (error) {
        console.error(error);
        showNotification("No se pudo eliminar la venta.");
    }
}

async function loadDashboard() {
    try {
        const response = await fetch("/api/dashboard/today");
        const data = await response.json();

        totalSales.textContent = formatCurrency(data.total_sales);
        totalUnits.textContent = data.total_units;
        operations.textContent = data.operations;
        bestProduct.textContent = data.best_product || "-";
    } catch (error) {
        console.error(error);
    }
}

async function loadSales() {
    try {
        const response = await fetch("/api/sales");
        const sales = await response.json();

        salesContainer.innerHTML = "";

        if (sales.length === 0) {
            salesContainer.innerHTML =
                '<div class="loading">Todavía no hay ventas.</div>';
            return;
        }

        sales.forEach(sale => {
            const item = document.createElement("div");
            item.className = "sale-item";

            const date = new Date(sale.sold_at);
            const time = date.toLocaleTimeString("es-AR", {
                hour: "2-digit",
                minute: "2-digit"
            });

            item.innerHTML = `
                <div>
                    <div class="sale-product">${sale.product}</div>
                    <div class="sale-info">
                        Cantidad: ${sale.quantity} · ${time}
                    </div>
                    <button
                        class="delete-button"
                        type="button"
                        data-sale-id="${sale.id}"
                        data-product-name="${sale.product}"
                    >
                        Eliminar pedido
                    </button>
                </div>
                <div class="sale-total">${formatCurrency(sale.total)}</div>
            `;

            const deleteButton = item.querySelector(".delete-button");

            deleteButton.addEventListener("click", () => {
                deleteSale(sale.id, sale.product);
            });

            salesContainer.appendChild(item);
        });
    } catch (error) {
        console.error(error);
    }
}

function showNotification(message) {
    notification.textContent = message;
    notification.classList.add("show");

    setTimeout(() => {
        notification.classList.remove("show");
    }, 1800);
}

document.addEventListener("DOMContentLoaded", () => {
    loadProducts();
    loadDashboard();
    loadSales();
});
