"""Initialize persistent fleet and accounts. Set passwords in the environment."""
import os
import database

def initialize():
    operator_password = os.environ["OPERATOR_PASSWORD"]
    driver_passwords = [os.environ[f"DRIVER{i}_PASSWORD"] for i in range(1, 4)]
    if any(len(p) < 12 for p in [operator_password, *driver_passwords]):
        raise ValueError("Use passwords of at least 12 characters")
    database.initialize_database()
    existing = {v["vehicle_name"]: v["vehicle_id"] for v in database.get_vehicles()}
    for i, (name, city) in enumerate([("Truck 101", "Dallas"), ("Van 202", "Austin"), ("Truck 303", "San Antonio")], 1):
        vid = existing.get(name)
        if vid is None:
            vid = database.save_vehicle({"vehicle_name": name, "location": city})
        if database.get_user_by_username(f"driver{i}") is None:
            database.create_user(f"driver{i}", driver_passwords[i-1], "driver", vid)
    if database.get_user_by_username("operator") is None:
        database.create_user("operator", operator_password, "operator")

if __name__ == "__main__":
    initialize()
    print("Fleet and accounts initialized.")
