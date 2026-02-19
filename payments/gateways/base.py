"""
MakeinWood — Payment Gateway Abstraction
Abstract base + gateway registry for multi-gateway support.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class PaymentIntent:
    gateway: str
    gateway_payment_id: str
    client_secret: Optional[str]
    amount: float
    currency: str
    status: str
    metadata: dict


@dataclass
class CaptureResult:
    success: bool
    gateway_payment_id: str
    amount: float
    fee: Optional[float]
    net_amount: Optional[float]
    error: Optional[str]


@dataclass
class RefundResult:
    success: bool
    gateway_refund_id: str
    amount: float
    error: Optional[str]


class PaymentGatewayBase(ABC):
    """Abstract interface that every payment gateway adapter must implement."""

    @abstractmethod
    def create_payment_intent(self, amount: float, currency: str, metadata: dict = None) -> PaymentIntent:
        """Create a payment intent / order on the gateway."""
        ...

    @abstractmethod
    def capture_payment(self, payment_intent_id: str) -> CaptureResult:
        """Capture an authorized payment."""
        ...

    @abstractmethod
    def refund_payment(self, payment_id: str, amount: float) -> RefundResult:
        """Issue a refund."""
        ...

    @abstractmethod
    def create_payment_link(self, amount: float, currency: str, order_id: str, expiry_minutes: int = 30) -> str:
        """Generate a hosted payment link (for social commerce)."""
        ...

    @abstractmethod
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify the authenticity of a webhook payload."""
        ...

    @abstractmethod
    def get_payment_status(self, payment_id: str) -> str:
        """Query payment status from the gateway."""
        ...


class GatewayRegistry:
    """Registry of available payment gateway adapters."""

    _gateways: Dict[str, PaymentGatewayBase] = {}

    @classmethod
    def register(cls, name: str, gateway: PaymentGatewayBase):
        cls._gateways[name] = gateway
        logger.info("payment_gateway_registered", gateway=name)

    @classmethod
    def get(cls, name: str) -> PaymentGatewayBase:
        if name not in cls._gateways:
            raise ValueError(f"Payment gateway '{name}' is not registered.")
        return cls._gateways[name]

    @classmethod
    def get_for_region(cls, country_code: str, currency: str, method: str) -> PaymentGatewayBase:
        """
        Resolve the best gateway for a given region/currency/payment method.
        Uses the payment_method_rules table in production.
        """
        from common.transaction import ReadOnlyConnection

        with ReadOnlyConnection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT gateway
                FROM payment_method_rules
                WHERE is_enabled = 1
                    AND method = ?
                    AND (country_code = ? OR country_code = '*' OR region_code = 
                         (SELECT region_code FROM country_regions WHERE country_code = ?))
                    AND (currency = ? OR currency = '*')
                ORDER BY 
                    CASE WHEN country_code = ? THEN 0 ELSE 1 END,
                    CASE WHEN currency = ? THEN 0 ELSE 1 END
                """,
                (method, country_code, country_code, currency, country_code, currency),
            )
            row = cursor.fetchone()

        if not row:
            # Fallback to default gateway
            if "stripe" in cls._gateways:
                return cls._gateways["stripe"]
            raise ValueError(f"No gateway available for {country_code}/{currency}/{method}")

        return cls.get(row[0])

    @classmethod
    def list_gateways(cls) -> list:
        return list(cls._gateways.keys())
