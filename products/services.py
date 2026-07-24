"""
MakeinWood — Product Service Layer
Business logic for products.
"""
import structlog
from products.repository import ProductRepository
from common.transaction import TransactionManager
from common.audit import audit_log
from common.exceptions import NotFoundError, ValidationError

logger = structlog.get_logger(__name__)


class ProductService:
    """Product business logic — orchestrates repository, rules, audit."""

    def __init__(self):
        self.repo = ProductRepository()

    def list_products(self, page=1, limit=20, status=None, category_id=None, category_slug=None,
                       product_ids=None, search=None, min_price=None, max_price=None,
                       sort="created_at", order="desc"):
        """List products with filters and pagination."""
        return self.repo.find_all(
            page=page, limit=limit, status=status,
            category_id=category_id, category_slug=category_slug,
            product_ids=product_ids,
            search=search, min_price=min_price, max_price=max_price,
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
        image_urls = list(data.get("image_urls") or [])
        if not image_urls:
            raise ValidationError("Upload at least one product image.")

        with TransactionManager() as txn:
            category_ids = self.repo.normalize_category_ids(data, txn)
            if not category_ids:
                raise ValidationError("Select a category or choose Other to create one.")

            payload = dict(data)
            payload["category_ids"] = category_ids
            payload["image_urls"] = image_urls

            product_id = self.repo.create(payload, txn)
            self.repo.sync_images(product_id, image_urls, txn)
            if data.get("variants") is not None:
                self.repo.sync_variants(product_id, data["variants"], txn)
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
            payload = dict(data)
            if "category_ids" in data or data.get("new_category_name"):
                category_ids = self.repo.normalize_category_ids(data, txn)
                if not category_ids:
                    raise ValidationError("Select a category or choose Other to create one.")
                payload["category_ids"] = category_ids

            if "image_urls" in data:
                image_urls = list(data.get("image_urls") or [])
                if not image_urls:
                    raise ValidationError("Upload at least one product image.")
                payload["image_urls"] = image_urls

            self.repo.update(product_id, payload, txn)
            if data.get("image_urls") is not None:
                image_urls = list(payload["image_urls"])
                primary_url = data.get("primary_image_url")
                if primary_url and primary_url in image_urls:
                    image_urls.remove(primary_url)
                    image_urls.insert(0, primary_url)
                elif primary_url:
                    image_urls.insert(0, primary_url)
                self.repo.sync_images(product_id, image_urls, txn)
            elif data.get("primary_image_url"):
                # Only primary_image_url provided — promote it without replacing all images
                self.repo.set_primary_image(product_id, data["primary_image_url"], txn)
            if data.get("variants") is not None:
                self.repo.sync_variants(product_id, data["variants"], txn)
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

    def list_groups(self) -> list:
        """Distinct variant group names for the admin autocomplete."""
        return self.repo.find_all_groups()

    def list_categories(self) -> list:
        """List active categories with their images for storefront display.

        Returns:
            List of category dicts with id, name, slug, description, image URL (if uploaded), and label.
        """
        return self.repo.find_all_categories()
