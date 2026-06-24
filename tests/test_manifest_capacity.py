from src.manifest_agent import ManifestAgent


SUPPLIES = [
    {"item": "water", "unit": "bottle", "weight_kg": 1.0, "priority": 1},
    {"item": "blankets", "unit": "blanket", "weight_kg": 2.0, "priority": 2},
    {"item": "batteries", "unit": "pack", "weight_kg": 0.4, "priority": 3},
]


def test_manifest_never_exceeds_vehicle_capacity():
    needs = [{"item": "water", "quantity": 100}, {"item": "blankets", "quantity": 50}]
    manifest = ManifestAgent().run(needs, SUPPLIES, vehicle_capacity_kg=25)

    assert manifest.total_weight_kg <= 25
    assert manifest.valid is True


def test_higher_priority_supplies_are_selected_first():
    needs = [{"item": "blankets", "quantity": 10}, {"item": "water", "quantity": 10}]
    manifest = ManifestAgent().run(needs, SUPPLIES, vehicle_capacity_kg=12)

    assert manifest.selected_items[0].item == "water"


def test_unmet_needs_are_reported():
    needs = [{"item": "water", "quantity": 100}]
    manifest = ManifestAgent().run(needs, SUPPLIES, vehicle_capacity_kg=10)

    assert manifest.unmet_requests
    assert manifest.unmet_requests[0]["unmet"] == 90
