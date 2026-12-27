import csv

from app.database import SessionLocal
from app.models import Restaurant, Dish


def parse_bool(value):
    return value.strip().lower() == "true"


def load_restaurants(db):
    restaurants = []

    with open("../dataset/restaurants.csv", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            restaurants.append(
                Restaurant(
                    id=row["id"],
                    name=row["name"],
                    city=row["city"],
                    cuisine=row["cuisine"],
                    description=row["description"],
                    lat=float(row["lat"]),
                    lng=float(row["lng"]),
                    rating=float(row["rating"]),
                    open_hours=row["open_hours"],
                    is_open=parse_bool(row["is_open"]),
                    price_band=int(row["price_band"])
                )
            )

    db.add_all(restaurants)
    db.flush()

    print(f"Loaded {len(restaurants)} restaurants")


def load_dishes(db):
    dishes = []

    with open("../dataset/dishes.csv", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            allergens = [
                item.strip()
                for item in row["allergens"].split(";")
                if item.strip()
            ]

            dishes.append(
                Dish(
                    id=row["id"],
                    restaurant_id=row["restaurant_id"],
                    name=row["name"],
                    veg_type=row["veg_type"],
                    jain_friendly=parse_bool(row["jain_friendly"]),
                    spice_level=int(row["spice_level"]),
                    allergens=allergens,
                    price=float(row["price"]),
                    prep_minutes=int(row["prep_minutes"]),
                    rating=float(row["rating"])
                )
            )

    db.add_all(dishes)
    print(f"Loaded {len(dishes)} dishes")


def main():
    db = SessionLocal()

    try:
        if db.query(Restaurant).count() > 0 or db.query(Dish).count() > 0:
            print("Dataset already exists. Import skipped.")
            return

        load_restaurants(db)
        load_dishes(db)

        db.commit()
        print("Dataset imported successfully!")

    except Exception as error:
        db.rollback()
        print("Import failed:", error)

    finally:
        db.close()


if __name__ == "__main__":
    main()
