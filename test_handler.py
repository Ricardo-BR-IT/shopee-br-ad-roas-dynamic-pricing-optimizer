import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook, validate_br_tax_id, generate_pix_crc16, verify_shopee_signature

def test_calculate_dynamic_price_floor_logic():
    """Test core business logic for price floor calculation with standard inputs."""
    payload = {
        "cost_of_goods_sold": 45.5,
        "fixed_item_fee_brl": 3.0,
        "target_roas": 4.5,
        "max_price_ceiling": 129.9
    }
    result = execute_action("calculate_dynamic_price_floor", payload, {})
    
    assert result["status"] == "success"
    assert "computed_floor" in result
    assert isinstance(result["computed_floor"], float)
    assert result["margin_breakdown"]["rate"] == 0.20  # 0.14 + 0.06
    assert result["margin_breakdown"]["fixed"] == 3.0

def test_sync_ad_performance_data_action():
    """Test sync action with and without tenant context."""
    payload = {"shop_id": 12345678}
    
    # Case: No token
    res1 = execute_action("sync_ad_performance_data", payload, {})
    assert res1["status"] == "synced"
    assert res1["api_connected"] is False
    
    # Case: With token
    res2 = execute_action("sync_ad_performance_data", payload, {"access_token": "secret_abc"})
    assert res2["api_connected"] is True

def test_update_listing_price_batch_edge_cases():
    """Test batch processing with empty and populated lists."""
    # Empty list
    res_empty = execute_action("update_listing_price_batch", {"skus": []}, {})
    assert res_empty["items_processed"] == 0
    
    # Populated list
    res_full = execute_action("update_listing_price_batch", {"skus": ["A1", "B2", "C3"]}, {})
    assert res_full["items_processed"] == 3

def test_handle_webhook_flow():
    """Test webhook classification and handling."""
    tenant = {"shop_id": 999}
    payload = {"shop_id": 999, "enable_auto_adjustment": True}
    
    # Valid event
    res = handle_webhook("order.paid", payload, tenant)
    assert res["handled"] is True
    assert res["shop_id"] == 999
    
    # Unsupported event
    res_bad = handle_webhook("order.cancelled", {}, tenant)
    assert res_bad["handled"] is False
    assert res_bad["reason"] == "unsupported"

def test_boundary_and_invalid_inputs():
    """Test resilience against malformed data and boundary conditions."""
    # Invalid numeric input
    res = execute_action("calculate_dynamic_price_floor", {"target_roas": "invalid"}, {})
    assert res["status"] == "error"
    
    # Zero ROAS (should hit safety ceiling)
    res_zero = execute_action("calculate_dynamic_price_floor", {"target_roas": 0}, {})
    assert res_zero["computed_floor"] == 999.99
    
    # Unknown action
    res_unknown = execute_action("unknown_action", {}, {})
    assert res_unknown["status"] == "error"
    assert "Unknown" in res_unknown["message"]

def test_utility_functions():
    """Test helper functions for tax and security."""
    # Tax ID validation
    assert validate_br_tax_id("123.456.789-00") is True
    assert validate_br_tax_id("123") is False
    
    # CRC16 PIX
    crc = generate_pix_crc16("00020126360014BR.GOV.BCB.PIX")
    assert len(crc) == 4
    assert crc.isalnum()
    
    # HMAC Signature
    secret = "supersecret"
    payload = '{"data": "test"}'
    import hmac, hashlib
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    assert verify_shopee_signature(payload, secret, sig) is True
    assert verify_shopee_signature(payload, "wrong", sig) is False