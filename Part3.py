from flask import Blueprint, jsonify
from sqlalchemy import func
from datetime import datetime, timedelta

@app.route("/api/companies/<int:company_id>/alerts/low-stock", methods=["GET"])
def low_stock_alerts(company_id):
    """
    Returns low-stock alerts for all products in a company across warehouses.
    Business logic:
      - Threshold varies per product (products.low_stock_threshold, default=10)
      - Only include products with sales activity in last 30 days
      - Must handle multiple warehouses
      - Include supplier info for reordering
    """

    days_window = 30
    cutoff_date = datetime.now() - timedelta(days=days_window)
    alerts = []

    # 1. Query inventory + product + warehouse
    inventories = (
        db.session.query(Inventory, Product, Warehouse)~
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .filter(Product.company_id == company_id)
        .all()
    )

    for inventory, product, warehouse in inventories:
        # 2. Get sales activity (using InventoryMovement)
        sales_last_30 = (
            db.session.query(func.sum(InventoryMovement.change))
            .filter(
                InventoryMovement.inventory_id == inventory.id,
                InventoryMovement.reason == "sale",
                InventoryMovement.created_at >= cutoff_date
            )
            .scalar() or 0
        )

        # Skip if no recent sales
        if sales_last_30 >= 0:  # sales are stored as -ve changes
            continue

        total_sold = abs(sales_last_30)
        daily_sales_rate = total_sold / days_window if total_sold > 0 else 0

        # 3. Threshold
        threshold = product.low_stock_threshold or 10

        # 4. Check if below threshold
        if inventory.quantity < threshold:
            # Estimate stockout days
            days_until_stockout = (
                int(inventory.quantity / daily_sales_rate)
                if daily_sales_rate > 0 else None
            )

            # 5. Supplier info (pick first linked supplier if exists)
            supplier_link = (
                db.session.query(Supplier, SupplierProduct)
                .join(SupplierProduct, Supplier.id == SupplierProduct.supplier_id)
                .filter(SupplierProduct.product_id == product.id)
                .first()
            )

            supplier_data = None
            if supplier_link:
                supplier, _ = supplier_link
                supplier_data = {
                    "id": supplier.id,
                    "name": supplier.name,
                    "contact_email": supplier.contact_info or None
                }

            # 6. Append alert
            alerts.append({
                "product_id": product.id,
                "product_name": product.name,
                "sku": product.sku,
                "warehouse_id": warehouse.id,
                "warehouse_name": warehouse.name,
                "current_stock": inventory.quantity,
                "threshold": threshold,
                "days_until_stockout": days_until_stockout,
                "supplier": supplier_data
            })

    return jsonify({
        "alerts": alerts,
        "total_alerts": len(alerts)
    })
