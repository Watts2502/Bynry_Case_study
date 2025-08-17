from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, Boolean, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

# --------------------------
# Company & Warehouses
# --------------------------
class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False)

    warehouses = relationship("Warehouse", back_populates="company")
    suppliers = relationship("Supplier", back_populates="company")


class Warehouse(Base):
    __tablename__ = "warehouses"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    name = Column(String(255), nullable=False)
    location = Column(String(255))  # could be address, geo-coords, etc.

    company = relationship("Company", back_populates="warehouses")
    inventories = relationship("Inventory", back_populates="warehouse")


# --------------------------
# Products
# --------------------------
class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    name = Column(String(255), nullable=False)
    sku = Column(String(100), unique=True, nullable=False)  # must be unique platform-wide
    price = Column(Numeric(10, 2), nullable=False)
    is_bundle = Column(Boolean, default=False)
    low_stock_threshold = Column(Integer, default=10)  # Default low stock threshold

    company = relationship("Company")
    inventories = relationship("Inventory", back_populates="product")

    # Bundled products: many-to-many self-relationship
    bundle_items = relationship("ProductBundle", foreign_keys="ProductBundle.bundle_id", back_populates="bundle")
    included_in_bundles = relationship("ProductBundle", foreign_keys="ProductBundle.product_id", back_populates="product")


# Join table for product bundles
class ProductBundle(Base):
    __tablename__ = "product_bundles"
    id = Column(Integer, primary_key=True)
    bundle_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, default=1)

    bundle = relationship("Product", foreign_keys=[bundle_id], back_populates="bundle_items")
    product = relationship("Product", foreign_keys=[product_id], back_populates="included_in_bundles")

    __table_args__ = (UniqueConstraint("bundle_id", "product_id", name="uq_bundle_product"),)


# --------------------------
# Inventory & Movements
# --------------------------
class Inventory(Base):
    __tablename__ = "inventories"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    quantity = Column(Integer, default=0)

    product = relationship("Product", back_populates="inventories")
    warehouse = relationship("Warehouse", back_populates="inventories")
    movements = relationship("InventoryMovement", back_populates="inventory")

    __table_args__ = (UniqueConstraint("product_id", "warehouse_id", name="uq_inventory"),)


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    id = Column(Integer, primary_key=True)
    inventory_id = Column(Integer, ForeignKey("inventories.id"), nullable=False)
    change = Column(Integer, nullable=False)  # positive for addition, negative for deduction
    reason = Column(String(255))  # For example: purchase, sale or adjustment
    created_at = Column(DateTime, default=datetime.now(), nullable=False)

    inventory = relationship("Inventory", back_populates="movements")


# --------------------------
# Suppliers
# --------------------------
class Supplier(Base):
    __tablename__ = "suppliers"
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    name = Column(String(255), nullable=False)
    contact_info = Column(Text)

    company = relationship("Company", back_populates="suppliers")
    products = relationship("SupplierProduct", back_populates="supplier")


class SupplierProduct(Base):
    __tablename__ = "supplier_products"
    id = Column(Integer, primary_key=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    cost_price = Column(Numeric(10, 2), nullable=False)

    supplier = relationship("Supplier", back_populates="products")
    product = relationship("Product")

    __table_args__ = (UniqueConstraint("supplier_id", "product_id", name="uq_supplier_product"),)
