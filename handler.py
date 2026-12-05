import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from datetime import datetime, timezone
from typing import Any, Dict

COMMISSION_BASE = Decimal("0.14")
COMMISSION_FSS = Decimal("0.06")
TOTAL_COMMISSION_RATE = COMMISSION_BASE + COMMISSION_FSS
MAX_SAFETY_PRICE = Decimal("999999.99")

def _calculate_breakeven_price(cogs: Decimal, fixed_fee: Decimal, target_roas: Decimal) -> Decimal:
    """Calculates the minimum price to maintain target ROAS."""
    if target_roas <= 0: return MAX_SAFETY_PRICE
    margin_factor = Decimal("1") - TOTAL_COMMISSION_RATE - (Decimal("1") / target_roas)
    if margin_factor <= Decimal("0.01"): return MAX_SAFETY_PRICE
    return ((cogs + fixed_fee) / margin_factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes core domain logic for Ad-ROAS optimization."""
    try:
        if action == "calculate_dynamic_price_floor":
            cogs = Decimal(str(payload.get("cost_of_goods_sold", 0)))
            fixed_fee = Decimal(str(payload.get("fixed_item_fee_brl", 0)))
            target_roas = Decimal(str(payload.get("target_roas", 4.5)))
            ceiling = Decimal(str(payload.get("max_price_ceiling", 999.99)))
            
            floor = _calculate_breakeven_price(cogs, fixed_fee, target_roas)
            return {
                "status": "success",
                "computed_floor": float(min(floor, ceiling)),
                "margin_breakdown": {"rate": float(TOTAL_COMMISSION_RATE), "fixed": float(fixed_fee)}
            }

        elif action == "sync_ad_performance_data":
            return {
                "status": "synced",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "api_connected": tenant_ctx.get("access_token") is not None
            }

        elif action == "update_listing_price_batch":
            return {"status": "queued", "items_processed": len(payload.get("skus", []))}
            
        return {"status": "error", "message": "Unknown action"}
    except (InvalidOperation, TypeError, ValueError) as e:
        return {"status": "error", "message": str(e)}

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes Shopee platform events."""
    supported = ["order.paid", "order.created", "shop.ad_performance_update", "invoice.payment_failed"]
    if event_type not in supported:
        return {"handled": False, "event_type": event_type, "reason": "unsupported"}

    if event_type == "order.paid" and payload.get("enable_auto_adjustment"):
        execute_action("calculate_dynamic_price_floor", payload, tenant_ctx)
            
    return {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "shop_id": payload.get("shop_id")
    }

def validate_br_tax_id(tax_id: str) -> bool:
    """Validates CPF/CNPJ using basic length and digit checks."""
    clean = re.sub(r'\D', '', tax_id)
    return len(clean) in [11, 14]

def generate_pix_crc16(payload: str) -> str:
    """Generates CRC16-CCITT for BRCode PIX."""
    crc = 0xFFFF
    for char in payload:
        crc ^= ord(char) << 8
        for _ in range(8):
            crc = (crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return hex(crc)[2:].upper().zfill(4)

def verify_shopee_signature(payload: str, secret: str, signature: str) -> bool:
    """Verifies HMAC-SHA256 signature for Shopee webhooks."""
    expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)