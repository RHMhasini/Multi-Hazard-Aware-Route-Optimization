"""Component 01 release 1.1 interpretation of unchanged Component 02 V1 edge maxima."""

from math import isfinite

FIELDS = ("dominant_hazard", "high_susceptibility_hazards")
FLOOD_HIGH = 0.564453125
LANDSLIDE_HIGH = 0.5
DIRECTORY = "outputs/road_hazard/c01_1_1_component02_v1"


def classify(coverage_status, flood_score, landslide_score):
    """Use original precision, including exact ties and inclusive high boundaries."""
    if coverage_status == "unknown" or any(
        value is None or not isfinite(value) for value in (flood_score, landslide_score)
    ):
        return "unknown", "unknown"
    if coverage_status not in ("full", "partial") or not (
        0 <= flood_score <= 1 and 0 <= landslide_score <= 1
    ):
        raise ValueError("Invalid V1 road assessment")
    dominant = "tie" if flood_score == landslide_score else (
        "flood" if flood_score > landslide_score else "landslide"
    )
    flood = flood_score >= FLOOD_HIGH
    landslide = landslide_score >= LANDSLIDE_HIGH
    if flood and landslide:
        return dominant, "both"
    return dominant, "flood" if flood else "landslide" if landslide else "neither"


def interpret(record):
    values = classify(record["coverage_status"], record["flood_score"], record["landslide_score"])
    return dict(zip(FIELDS, values, strict=True))
