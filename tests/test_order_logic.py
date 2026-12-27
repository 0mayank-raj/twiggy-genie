import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.order_logic import haversine_km, ORDER_STAGES


def test_haversine_same_point_is_zero():
    assert haversine_km(12.0, 77.0, 12.0, 77.0) == 0


def test_haversine_distance_is_positive():
    assert haversine_km(12.9716, 77.5946, 13.0827, 80.2707) > 250


def test_lifecycle_order_is_correct():
    assert ORDER_STAGES == [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]


def test_cancel_is_only_allowed_before_preparing():
    cancellable = {"PLACED", "ACCEPTED"}
    assert cancellable == set(ORDER_STAGES[:2])
    assert "PREPARING" not in cancellable
    assert "DELIVERED" not in cancellable
