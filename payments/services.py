import base64
import hashlib
import json
import uuid
from decimal import Decimal

import requests
from django.conf import settings

MIDTRANS_SANDBOX_URL = "https://app.sandbox.midtrans.com/snap/v1/transactions"
MIDTRANS_PRODUCTION_URL = "https://app.midtrans.com/snap/v1/transactions"


class MidtransError(Exception):
    pass


def _get_server_key() -> str:
    server_key = getattr(settings, "MIDTRANS_SERVER_KEY", None)
    if not server_key:
        raise MidtransError("MIDTRANS_SERVER_KEY belum diset.")
    return server_key


def get_midtrans_base_url() -> str:
    is_production = getattr(settings, "MIDTRANS_IS_PRODUCTION", False)
    return MIDTRANS_PRODUCTION_URL if is_production else MIDTRANS_SANDBOX_URL


def build_basic_auth_header(server_key: str) -> dict[str, str]:
    token = base64.b64encode(f"{server_key}:".encode("ascii")).decode("ascii")
    return {"Authorization": f"Basic {token}", "Content-Type": "application/json"}


def create_midtrans_transaction(order_id: str, amount: Decimal, customer: dict, items: list[dict] | None = None) -> dict:
    server_key = _get_server_key()
    payload = {
        "transaction_details": {
            "order_id": order_id,
            "gross_amount": int(amount),
        },
        "customer_details": customer,
    }
    if items:
        payload["item_details"] = items

    headers = build_basic_auth_header(server_key)
    response = requests.post(
        get_midtrans_base_url(),
        headers=headers,
        data=json.dumps(payload),
        timeout=30,
    )
    if response.status_code >= 400:
        raise MidtransError(f"Gagal membuat transaksi Midtrans: {response.text}")
    return response.json()


def verify_midtrans_signature(order_id: str, status_code: str, gross_amount: str, signature_key: str) -> bool:
    server_key = _get_server_key()
    payload = f"{order_id}{status_code}{gross_amount}{server_key}"
    expected_signature = hashlib.sha512(payload.encode("utf-8")).hexdigest()
    return expected_signature == signature_key


def generate_order_id(prefix: str = "PAY") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"

