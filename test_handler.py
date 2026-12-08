"""
test_handler.py - Pytest Suite for handler.py
"""

from decimal import Decimal
import pytest
from handler import (
    execute_action,
    handle_webhook,
    validate_cnpj,
    compute_crc16_ccitt,
    verify_mercadopago_hmac,
    DEFAULT_PAYLOAD,
)


def test_default_payload_sync_settlements() -> None:
    """Test default sample payload on primary action sync_mercadopago_settlements."""
    tenant_ctx = {"tenant_id": "tenant_abc", "access_token": "TEST_TOKEN"}
    result = execute_action("sync_mercadopago_settlements", DEFAULT_PAYLOAD, tenant_ctx)

    assert result["status"] == "success"
    assert result["action"] == "sync_mercadopago_settlements"
    assert result["merchant_id"] == "MP_BR_99834102"
    assert result["collection_id"] == 8943210984
    assert result["gross_amount"] == 1500.0
    assert result["payment_method_id"] == "pix"
    assert result["liberation_term_days"] == 0
    assert result["official_mp_rate_pct"] == 0.99
    assert result["official_fee_amount"] == 14.85
    assert result["contracted_fee_amount"] == 14.85
    assert result["mdr_variance_amount"] == 0.0
    assert result["net_liberation_amount"] == 1485.15
    assert result["api_synced_live"] is True
    assert "timestamp" in result


def test_secondary_actions_and_edge_cases() -> None:
    """Test secondary actions and realistic B2B edge-case values."""
    tenant_ctx = {"tenant_id": "tenant_xyz"}

    # Test calculate_liberation_margin with credit_card method
    payload_margin = {
        "gross_amount": 2500.50,
        "payment_method_id": "credit_card",
    }
    res_margin = execute_action("calculate_liberation_margin", payload_margin, tenant_ctx)
    assert res_margin["status"] == "success"
    assert res_margin["action"] == "calculate_liberation_margin"
    assert res_margin["gross_amount"] == 2500.50
    assert "liberation_matrix" in res_margin
    assert "D+0" in res_margin["liberation_matrix"]
    assert "D+14" in res_margin["liberation_matrix"]
    assert "D+30" in res_margin["liberation_matrix"]
    assert isinstance(res_margin["liquidity_acceleration_cost"], float)

    # Test audit_marketplace_splits with simulate_split = False (gross <= 1000)
    payload_split = {
        "gross_amount": 800.00,
        "simulate_split": False,
    }
    res_split = execute_action("audit_marketplace_splits", payload_split, tenant_ctx)
    assert res_split["status"] == "success"
    assert res_split["action"] == "audit_marketplace_splits"
    assert res_split["gross_amount"] == 800.00
    assert res_split["platform_commission"] == 120.00
    assert res_split["vendor_payout"] == 680.00
    assert res_split["split_leakage_detected"] is False
    assert res_split["split_leakage_amount"] == 0.0
    assert res_split["audit_verdict"] == "COMPLIANT"


def test_handle_webhook_routing() -> None:
    """Test handle_webhook with various webhook event types verifying correct routing and handled status."""
    tenant_ctx = {"tenant_id": "tenant_hook_123"}
    payload = {"gross_amount": 5000.0, "payment_method_id": "ticket"}

    # Event containing "split" should route to audit_marketplace_splits
    split_event = handle_webhook("merchant.order.split.created", payload, tenant_ctx)
    assert split_event["handled"] is True
    assert split_event["event_type"] == "merchant.order.split.created"
    assert split_event["action_routed"] == "audit_marketplace_splits"
    assert split_event["tenant_id"] == "tenant_hook_123"
    assert split_event["execution_result"]["action"] == "audit_marketplace_splits"

    # Event containing "liberation" should route to calculate_liberation_margin
    lib_event = handle_webhook("payment.liberation.margin.updated", payload, tenant_ctx)
    assert lib_event["handled"] is True
    assert lib_event["action_routed"] == "calculate_liberation_margin"
    assert lib_event["execution_result"]["action"] == "calculate_liberation_margin"

    # Default routing test for unknown event types
    default_event = handle_webhook("payment.created", payload, tenant_ctx)
    assert default_event["handled"] is True
    assert default_event["action_routed"] == "sync_mercadopago_settlements"
    assert default_event["execution_result"]["action"] == "sync_mercadopago_settlements"


def test_boundary_zero_invalid_and_utilities() -> None:
    """Test boundary, zero, invalid values, and auxiliary domain utilities."""
    tenant_ctx = {"tenant_id": "tenant_edge"}

    # Invalid payload type should raise ValueError in execute_action
    with pytest.raises(ValueError):
        execute_action("sync_mercadopago_settlements", "not_a_dict", tenant_ctx)  # type: ignore

    # Zero gross amount boundary test
    zero_payload = {"gross_amount": 0.0, "payment_method_id": "pix"}
    res_zero = execute_action("sync_mercadopago_settlements", zero_payload, tenant_ctx)
    assert res_zero["gross_amount"] == 0.0
    assert res_zero["official_fee_amount"] == 0.0
    assert res_zero["net_liberation_amount"] == 0.0

    # Test CNPJ validation utility
    assert validate_cnpj("00.000.000/0001-91") is True
    assert validate_cnpj("11111111111111") is False
    assert validate_cnpj("123") is False

    # Test CRC16-CCITT utility
    crc_result = compute_crc16_ccitt("000201010212")
    assert isinstance(crc_result, str)
    assert len(crc_result) == 4

    # Test HMAC verification utility
    body = b"test_body"
    secret = "secret_key"
    invalid_sig = "ts=123,v1=badhash"
    assert verify_mercadopago_hmac(body, invalid_sig, secret) is False
    assert verify_mercadopago_hmac(body, "", secret) is False