"""
MakeinWood — Product Service Layer
Business logic for products.
"""
import structlog
from products.repository import ProductRepository
from common.transaction import TransactionManager
from common.audit import audit_log
from common.exceptions import NotFoundError

logger = structlog.get_logger(__name__)


class ProductService:
    """Product business logic — orchestrates repository, rules, audit."""

    def __init__(self):
        self.repo = ProductRepository()

    def list_products(self, page=1, limit=20, status=None, category_id=None, search=None, sort="created_at", order="desc"):
        """List products with filters and pagination."""
        return self.repo.find_all(
            page=page, limit=limit, status=status,
            category_id=category_id, search=search,
            sort=sort, order=order,
        )

    def get_product(self, product_id: str) -> dict:
        """Get a single product by ID."""
        product = self.repo.find_by_id(product_id)
        if not product:
            raise NotFoundError("Product", product_id)
        return product

    def get_product_by_slug(self, slug: str) -> dict:
        """Get a product by slug (for storefront)."""
        product = self.repo.find_by_slug(slug)
        if not product:
            raise NotFoundError("Product", slug)
        return product

    def create_product(self, data: dict, actor_id: str) -> dict:
        """Create a new product."""
        with TransactionManager() as txn:
            product_id = self.repo.create(data, txn)
            if data.get("image_urls"):
                self.repo.sync_images(product_id, data["image_urls"], txn)
            txn.commit()

        audit_log(
            "product.created",
            resource_type="product",
            resource_id=product_id,
            details={"name": data["name"], "status": data.get("status", "draft")},
            actor_id=actor_id,
        )

        logger.info("product_created", product_id=product_id, name=data["name"])
        return self.repo.find_by_id(product_id)

    def update_product(self, product_id: str, data: dict, actor_id: str) -> dict:
        """Update an existing product."""
        existing = self.repo.find_by_id(product_id)
        if not existing:
            raise NotFoundError("Product", product_id)

        with TransactionManager() as txn:
            self.repo.update(product_id, data, txn)
            if data.get("image_urls") is not None:
                self.repo.sync_images(product_id, data["image_urls"], txn)
            txn.commit()

        audit_log(
            "product.updated",
            resource_type="product",
            resource_id=product_id,
            details={"changed_fields": list(data.keys())},
            actor_id=actor_id,
        )

        logger.info("product_updated", product_id=product_id)
        return self.repo.find_by_id(product_id)

    def delete_product(self, product_id: str, actor_id: str):
        """Soft-delete (archive) a product."""
        existing = self.repo.find_by_id(product_id)
        if not existing:
            raise NotFoundError("Product", product_id)

        with TransactionManager() as txn:
            self.repo.delete(product_id, txn)
            txn.commit()

        audit_log(
            "product.deleted",
            resource_type="product",
            resource_id=product_id,
            details={"name": existing["name"]},
            actor_id=actor_id,
        )

        logger.info("product_deleted", product_id=product_id)
