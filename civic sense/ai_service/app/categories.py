CIVIC_CATEGORIES = [
    ("potholes_roads", "Potholes and damaged roads"),
    ("garbage_waste", "Garbage accumulation and overflowing bins"),
    ("water_leakage", "Water leakage and pipeline damage"),
    ("broken_streetlights", "Broken streetlights"),
    ("drainage_sewage", "Drainage and sewage problems"),
    ("damaged_infrastructure", "Damaged public infrastructure"),
    ("waterlogging_flooding", "Waterlogging and flooding"),
    ("other", "Other civic problems"),
]

CATEGORY_SLUGS = [slug for slug, _ in CIVIC_CATEGORIES]
CATEGORY_NAME_MAP = dict(CIVIC_CATEGORIES)
