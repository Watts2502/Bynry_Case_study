from flask import request, jsonify
from decimal import Decimal
from sqlalchemy import IntegrityError

@app.route('/api/products', methods=['POST'])
def create_product():
    data = request.get_json()

    # Validate required fields
    required_fields = ["name", "sku", "price"]
    missing = [f for f in required_fields if f not in data]

    if missing:
        return jsonify({"error", f"Missing fields: {', '.join(missing)}"}), 400

    try:
        # Ensure price is a valid number
        price = Decimal((data["price"]))
        if price <= 0:
            return jsonify({"error": "Price must be positive"}), 400
    except Exception:
        return jsonify({"error": "Invalid price format"}), 400
    
    # SKU uniqueness check
    if Product.query.filter_by(sku=data["sku"]).first:
        return jsonify({"error": "SKU already exists"}), 400
    
    try:
        # Create product (no warehouse_id)
        product = Product(
            name=data["name"],
            sku=data["sku"],
            price=price
        )
        db.session.add(product)
        db.session.flush() # Get product.id without committing yet

        # Optional inventory to support new products without any initial stock
        if "warehouse_id" in data and "initial_quantity" in data:
            initial_quantity = max(0, int(data["initial_quantity"])) # Ensure non-negative quantity
            inventory = Inventory(
                product_id=product.id,
                warehouse_id=data["warehouse_id"],
                quantity=initial_quantity
            )
            db.session.add(inventory)
        
        # Single commit for both product and inventory
        db.session.commit()
    
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Database constraint error"}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
    
    # Return success response with all product details
    return jsonify({
        "message": "Product created successfully",
        "product": {
            "id": product.id,
            "name": product.name,
            "sku": product.sku,
            "price": str(product.price)
        }
    }), 201