from math import radians, sin, cos, sqrt, atan2

ORDER_STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
CITY_CENTRES = {
    "bengaluru": (12.9716, 77.5946), "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090), "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707), "pune": (18.5204, 73.8567),
}

def haversine_km(lat1, lon1, lat2, lon2):
    radius = 6371.0
    dlat, dlon = radians(lat2-lat1), radians(lon2-lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(dlon/2)**2
    return 2 * radius * atan2(sqrt(a), sqrt(1-a))
