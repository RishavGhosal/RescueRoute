from __future__ import annotations

from typing import Any

from .schemas import ManifestItem, ManifestResult


class ManifestAgent:
    def run(
        self,
        shelter_needs: list[dict[str, Any]],
        supplies: list[dict[str, Any]],
        vehicle_capacity_kg: float,
    ) -> ManifestResult:
        supply_lookup = {supply["item"]: supply for supply in supplies}
        ordered_needs = sorted(
            shelter_needs,
            key=lambda need: (
                supply_lookup.get(need["item"], {}).get("priority", 99),
                need["item"],
            ),
        )

        selected: list[ManifestItem] = []
        unmet: list[dict[str, Any]] = []
        total_weight = 0.0

        for need in ordered_needs:
            item = need["item"]
            requested_qty = int(need["quantity"])
            supply = supply_lookup.get(item)
            if supply is None:
                unmet.append({"item": item, "requested": requested_qty, "selected": 0, "reason": "No supply definition"})
                continue

            item_weight = float(supply["weight_kg"])
            available_weight = max(0.0, vehicle_capacity_kg - total_weight)
            fit_qty = int(available_weight // item_weight) if item_weight > 0 else requested_qty
            selected_qty = min(requested_qty, fit_qty)

            if selected_qty > 0:
                selected_weight = selected_qty * item_weight
                total_weight += selected_weight
                selected.append(
                    ManifestItem(
                        item=item,
                        quantity=selected_qty,
                        unit=supply["unit"],
                        weight_kg=selected_weight,
                        priority=int(supply["priority"]),
                    )
                )

            if selected_qty < requested_qty:
                unmet.append(
                    {
                        "item": item,
                        "requested": requested_qty,
                        "selected": selected_qty,
                        "unmet": requested_qty - selected_qty,
                        "reason": "Vehicle capacity limit",
                    }
                )

        remaining = vehicle_capacity_kg - total_weight
        return ManifestResult(
            selected_items=selected,
            total_weight_kg=round(total_weight, 2),
            remaining_capacity_kg=round(remaining, 2),
            unmet_requests=unmet,
            explanation="Selected highest-priority requested supplies first while staying within vehicle payload capacity.",
            valid=total_weight <= vehicle_capacity_kg,
        )
