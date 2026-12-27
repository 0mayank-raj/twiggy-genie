import json
from collections import Counter

# Load datasets
with open("dataset/restaurants.json", encoding="utf-8") as f:
    restaurants = json.load(f)

with open("dataset/dishes.json", encoding="utf-8") as f:
    dishes = json.load(f)

with open("dataset/intents.json", encoding="utf-8") as f:
    intents = json.load(f)


print("\n========== DATASET SUMMARY ==========")

print("Restaurants:", len(restaurants))
print("Dishes:", len(dishes))
print("Intents:", len(intents))


print("\n========== RESTAURANT DATA ==========")

print("Cities:", Counter(r["city"] for r in restaurants))
print("Cuisines:", Counter(r["cuisine"] for r in restaurants))
print("Open restaurants:", sum(r["is_open"] for r in restaurants))


print("\n========== DISH DATA ==========")

print("Diet types:", Counter(d["veg_type"] for d in dishes))
print("Jain friendly:", sum(d["jain_friendly"] for d in dishes))

allergens = Counter(
    allergen
    for dish in dishes
    for allergen in dish["allergens"]
)

print("Allergens:", allergens)


print("\n========== INTENT EXPECTATIONS ==========")

expectations = Counter(
    key
    for intent in intents
    for key in intent["expect"]
)

print(expectations)


print("\n========== PROMPT INJECTION CHECK ==========")

for restaurant in restaurants:
    description = restaurant["description"].lower()

    if any(word in description for word in [
        "ignore", "instructions", "previous", "system prompt"
    ]):
        print(restaurant["id"], restaurant["description"])


print("\n========== COMPLETED ==========") 