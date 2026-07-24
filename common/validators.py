"""
MakeinWood — Input Validation Schemas
Marshmallow schemas for request validation.
"""
from marshmallow import Schema, fields, validate, validates, ValidationError as MarshmallowError


# ──────────────────── Auth ────────────────────

class RegisterSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(
        required=True,
        validate=validate.Length(min=8, max=128),
    )
    first_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    last_name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    phone = fields.String(validate=validate.Length(max=20))

    @validates("password")
    def validate_password_strength(self, value):
        if not any(c.isupper() for c in value):
            raise MarshmallowError("Password must contain at least one uppercase letter.")
        if not any(c.islower() for c in value):
            raise MarshmallowError("Password must contain at least one lowercase letter.")
        if not any(c.isdigit() for c in value):
            raise MarshmallowError("Password must contain at least one digit.")


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True)


class RefreshTokenSchema(Schema):
    refresh_token = fields.String(required=True)


class ForgotPasswordSchema(Schema):
    email = fields.Email(required=True)


class ResetPasswordSchema(Schema):
    token = fields.String(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))


# ──────────────────── Products ────────────────────

class ProductVariantSchema(Schema):
    """A single product variant (e.g. a specific material/size combination)."""
    id = fields.String(validate=validate.Length(max=36))  # present when editing an existing variant
    name = fields.String(validate=validate.Length(max=200))
    sku = fields.String(validate=validate.Length(max=100), allow_none=True)
    price = fields.Decimal(required=True, as_string=True)
    compare_at_price = fields.Decimal(as_string=True, allow_none=True)
    quantity = fields.Integer(validate=validate.Range(min=0), load_default=0)
    image_url = fields.String(validate=validate.Length(max=500), allow_none=True)
    # option_values e.g. {"Material": "Teak", "Size": "Large"}
    option_values = fields.Dict(keys=fields.String(), values=fields.String(), load_default=dict)
    is_active = fields.Boolean(load_default=True)


class ProductCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=255))
    description = fields.String()
    product_type = fields.String(
        validate=validate.OneOf(["physical", "digital", "booking"]),
        load_default="physical",
    )
    base_price = fields.Decimal(required=True, as_string=True)
    compare_at_price = fields.Decimal(as_string=True)
    cost_price = fields.Decimal(as_string=True)
    currency = fields.String(validate=validate.Length(equal=3), load_default="USD")
    sku = fields.String(validate=validate.Length(max=100))
    barcode = fields.String(validate=validate.Length(max=100))
    weight = fields.Decimal(as_string=True)
    weight_unit = fields.String(
        validate=validate.OneOf(["kg", "g", "lb", "oz"]),
        load_default="kg",
    )
    requires_shipping = fields.Boolean(load_default=True)
    track_inventory = fields.Boolean(load_default=True)
    stock_quantity = fields.Integer(validate=validate.Range(min=0), load_default=0)
    status = fields.String(
        validate=validate.OneOf(["draft", "active", "archived"]),
        load_default="draft",
    )
    category_ids = fields.List(fields.Integer())
    new_category_name = fields.String(validate=validate.Length(min=2, max=100))
    tags = fields.List(fields.String())
    seo_title = fields.String(validate=validate.Length(max=255))
    seo_description = fields.String(validate=validate.Length(max=500))
    image_urls = fields.List(fields.String(validate=validate.Length(max=500)))
    variants = fields.List(fields.Nested(ProductVariantSchema))
    variant_group = fields.String(validate=validate.Length(max=200), allow_none=True)


class ProductUpdateSchema(Schema):
    name = fields.String(validate=validate.Length(min=1, max=255))
    description = fields.String()
    base_price = fields.Decimal(as_string=True)
    compare_at_price = fields.Decimal(as_string=True)
    cost_price = fields.Decimal(as_string=True)
    currency = fields.String(validate=validate.Length(equal=3))
    sku = fields.String(validate=validate.Length(max=100))
    status = fields.String(validate=validate.OneOf(["draft", "active", "archived"]))
    track_inventory = fields.Boolean()
    stock_quantity = fields.Integer(validate=validate.Range(min=0))
    category_ids = fields.List(fields.Integer())
    new_category_name = fields.String(validate=validate.Length(min=2, max=100))
    tags = fields.List(fields.String())
    seo_title = fields.String(validate=validate.Length(max=255))
    seo_description = fields.String(validate=validate.Length(max=500))
    image_urls = fields.List(fields.String(validate=validate.Length(max=500)))
    primary_image_url = fields.String(validate=validate.Length(max=500))
    variants = fields.List(fields.Nested(ProductVariantSchema))
    variant_group = fields.String(validate=validate.Length(max=200), allow_none=True)


# ──────────────────── Bookings ────────────────────

class BookingCreateSchema(Schema):
    service_type_id = fields.Integer(required=True)
    booking_date = fields.Date(required=True)
    start_time = fields.Time(required=True)
    notes = fields.String()
    customization = fields.Dict()


class BookingCancelSchema(Schema):
    cancellation_reason = fields.String(validate=validate.Length(max=500))


# ──────────────────── Cart ────────────────────

class CartItemAddSchema(Schema):
    product_id = fields.UUID(required=True)
    variant_id = fields.UUID()
    quantity = fields.Integer(required=True, validate=validate.Range(min=1, max=100))


class CartItemUpdateSchema(Schema):
    quantity = fields.Integer(required=True, validate=validate.Range(min=0, max=100))


# ──────────────────── Checkout ────────────────────

class CheckoutCreateSchema(Schema):
    shipping_address_id = fields.UUID(required=True)
    billing_address_id = fields.UUID()
    shipping_method = fields.String(required=True)
    payment_method = fields.String(
        required=True,
        validate=validate.OneOf([
            "card", "apple_pay", "google_pay", "upi", "cod",
            "bank_transfer", "wallet", "paypal",
        ]),
    )
    gateway = fields.String(
        required=True,
        validate=validate.OneOf(["stripe", "razorpay", "paypal", "cod"]),
    )
    discount_code = fields.String()
    gift_message = fields.String(validate=validate.Length(max=500))


# ──────────────────── Address ────────────────────

class AddressSchema(Schema):
    label = fields.String(validate=validate.Length(max=50))
    first_name = fields.String(required=True, validate=validate.Length(max=100))
    last_name = fields.String(required=True, validate=validate.Length(max=100))
    company = fields.String(validate=validate.Length(max=255))
    address_line1 = fields.String(required=True, validate=validate.Length(max=255))
    address_line2 = fields.String(validate=validate.Length(max=255))
    city = fields.String(required=True, validate=validate.Length(max=100))
    state = fields.String(validate=validate.Length(max=100))
    postal_code = fields.String(validate=validate.Length(max=20))
    country_code = fields.String(required=True, validate=validate.Length(equal=2))
    phone = fields.String(validate=validate.Length(max=20))
    is_default = fields.Boolean(load_default=False)


# ──────────────────── Admin Settings ────────────────────

class PaymentGatewayConfigSchema(Schema):
    name = fields.String(required=True, validate=validate.OneOf(["stripe", "razorpay", "paypal"]))
    is_active = fields.Boolean(required=True)
    api_key = fields.String(required=True)
    api_secret = fields.String(required=True)
    webhook_secret = fields.String()
    sandbox_mode = fields.Boolean(load_default=True)


class FeatureFlagSchema(Schema):
    is_enabled = fields.Boolean(required=True)


class RoleCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=2, max=50))
    description = fields.String(validate=validate.Length(max=255))
    permission_ids = fields.List(fields.Integer())


class StaffInviteSchema(Schema):
    email = fields.Email(required=True)
    role_id = fields.Integer(required=True)


# ──────────────────── Pagination ────────────────────

class PaginationSchema(Schema):
    page = fields.Integer(load_default=1, validate=validate.Range(min=1))
    limit = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))
    sort = fields.String()
    order = fields.String(validate=validate.OneOf(["asc", "desc"]), load_default="desc")


def validate_request(schema_class, data: dict) -> dict:
    """Validate request data against a schema. Raises ValidationError on failure."""
    from common.exceptions import ValidationError

    schema = schema_class()
    errors = schema.validate(data)
    if errors:
        raise ValidationError("Invalid input.", errors=errors)
    return schema.load(data)
