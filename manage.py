"""Command-line helper for setting the system up.

    python manage.py init-db
    python manage.py seed-demo                       # sample cafe + demo accounts (for testing/demo only)
    python manage.py create-admin --restaurant-name "Joe's Cafe" --name "Joe" --email joe@example.com
    python manage.py create-rider --name "Ahmed" --email ahmed@example.com
    python manage.py set-password --email someone@example.com
"""
import argparse
import getpass
import sys

from app import create_app
from business.errors import ServiceError
from container import ServiceContainer
from data_access.database import Database

DEMO_MENU = [
    ("Espresso", "Double shot", "Coffee", 250),
    ("Cappuccino", "Espresso with steamed milk foam", "Coffee", 350),
    ("Caffe Latte", "Smooth and milky", "Coffee", 380),
    ("Cold Coffee", "Iced, blended with ice cream", "Coffee", 420),
    ("Club Sandwich", "Chicken, egg, cheese, fries", "Food", 650),
    ("Chicken Burger", "Crispy fillet with house sauce", "Food", 600),
    ("French Fries", "Salted, with ketchup", "Food", 250),
    ("Chocolate Brownie", "Warm, with chocolate sauce", "Dessert", 300),
    ("Cheesecake Slice", "New York style", "Dessert", 450),
]


def _password(args, label="Password"):
    if args.password:
        return args.password
    first = getpass.getpass(f"{label}: ")
    if first != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match.")
    return first


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db")
    sub.add_parser("seed-demo")
    p = sub.add_parser("create-admin")
    p.add_argument("--restaurant-name", help="creates a new restaurant with this name")
    p.add_argument("--restaurant-id", type=int, help="or attach the admin to an existing restaurant")
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--password")
    p = sub.add_parser("create-rider")
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--phone", default="")
    p.add_argument("--password")
    p = sub.add_parser("set-password")
    p.add_argument("--email", required=True)
    p.add_argument("--password")
    args = parser.parse_args()

    app = create_app()  # also creates the tables if they are missing
    db = Database(app.config["DATABASE"])
    svc = ServiceContainer(db, app.config["TIMEZONE"])
    try:
        if args.cmd == "init-db":
            print(f"Database ready at {app.config['DATABASE']}")
        elif args.cmd == "seed-demo":
            if svc.restaurants_repo.list_all():
                sys.exit("The database already has a restaurant; refusing to add demo data.")
            rid = svc.restaurants_repo.create("Demo Cafe", "Main Boulevard", "0300 0000000", 100, 300)
            admin = svc.auth.create_admin("Demo Owner", "admin@cafe.local", "admin12345", rid)
            for name, desc, cat, price in DEMO_MENU:
                svc.menu.add_item(admin, name, desc, cat, price)
            svc.auth.create_rider("Demo Rider", "rider@cafe.local", "rider12345", "0301 1111111")
            svc.auth.register_customer("Demo Customer", "customer@cafe.local", "customer12345", "0333 2222222",
                                       "House 12, Street 4, Gulberg")
            print("Demo data created. Logins (CHANGE OR DELETE before real use):")
            print("  admin@cafe.local / admin12345\n  rider@cafe.local / rider12345\n  customer@cafe.local / customer12345")
        elif args.cmd == "create-admin":
            rid = args.restaurant_id
            if rid is None:
                if not args.restaurant_name:
                    sys.exit("Give --restaurant-name (new) or --restaurant-id (existing).")
                rid = svc.restaurants_repo.create(args.restaurant_name)
            elif svc.restaurants_repo.get(rid) is None:
                sys.exit(f"No restaurant with id {rid}.")
            user = svc.auth.create_admin(args.name, args.email, _password(args), rid)
            print(f"Admin {user.email} created for restaurant id {rid}.")
        elif args.cmd == "create-rider":
            user = svc.auth.create_rider(args.name, args.email, _password(args), args.phone)
            print(f"Rider {user.email} created.")
        elif args.cmd == "set-password":
            svc.auth.set_password(args.email, _password(args, "New password"))
            print("Password updated.")
    except ServiceError as error:
        sys.exit(f"Error: {error}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
