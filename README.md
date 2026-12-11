# Food Delivery Management System (FDMS)

A phone-friendly web app for a cafe: customers browse the menu and order, the cafe accepts and prepares
orders, delivery riders collect and deliver them, and everybody sees live order status.

**Stack:** Python 3.10+ · Flask · SQLite · plain HTML/CSS (no build step)
**Architecture:** Layered (Presentation → Business Logic → Data Access), as in the SDA design.

---

## 1. Run it on your computer (5 minutes)

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows      (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt

python manage.py seed-demo        # optional: sample cafe + demo accounts
python app.py                     # open http://localhost:5000
```

Demo logins (created by `seed-demo`, **for testing only**):

| Role | Email | Password |
|---|---|---|
| Restaurant admin | admin@cafe.local | admin12345 |
| Rider | rider@cafe.local | rider12345 |
| Customer | customer@cafe.local | customer12345 |

Open three browser windows (or use a private window) to play all three roles at once.
To test from your phone, put it on the same Wi-Fi and open `http://<your-computer-ip>:5000`.

## 2. Set it up for the real cafe

Do **not** run `seed-demo` on the real database. Instead:

```bash
python manage.py create-admin --restaurant-name "Cafe Name" --name "Owner Name" --email owner@example.com
python manage.py create-rider --name "Ahmed" --email ahmed@example.com --phone "0300 1234567"
```

Then log in as the owner and use the app itself:

* **Menu** – add items, prices, categories; mark items sold out with one tap.
* **Riders** – create more rider accounts (you give them the email + password).
* **Settings** – restaurant name, address, phone, delivery fee, minimum order.
* **Orders** – the live order board. A beep plays and the page refreshes when a new order arrives
  (keep this page open on the cafe's tablet/PC). **Open/Closed** button pauses ordering.

Forgot a password? `python manage.py set-password --email someone@example.com`

Customers register themselves. Payment is **cash on delivery**; the payment record is marked *Paid*
automatically when the rider marks the order delivered.

### Settings (environment variables, all optional)

| Variable | Default | Meaning |
|---|---|---|
| `FDMS_SITE_NAME` | `Cafe Orders` | Name shown in the top bar |
| `FDMS_CURRENCY` | `Rs` | Currency label |
| `FDMS_TIMEZONE` | `Asia/Karachi` | Used to show times and "today" totals |
| `FDMS_SECRET_KEY` | auto-generated in `instance/secret_key` | Signs login cookies |
| `FDMS_DATABASE` | `instance/fdms.sqlite3` | Database file location |
| `FDMS_HTTPS` | off | Set to `1` once the site is served over HTTPS |

## 3. Putting it online so customers can order from home

Phones outside the cafe's Wi-Fi need a public address, so the app must be hosted:

1. Use any host that runs a Python WSGI app (for example PythonAnywhere, or a small VPS). The entry point is
   `wsgi.py` (`application`). Do not use `python app.py` in production; use a real server such as
   `waitress-serve --port 8000 wsgi:application` or gunicorn.
2. Serve it over **HTTPS** and set `FDMS_HTTPS=1` and a fixed `FDMS_SECRET_KEY`.
3. Make sure the `instance/` folder (it holds the database) is on persistent storage.
4. **Back up** `instance/fdms.sqlite3` regularly, e.g. `sqlite3 instance/fdms.sqlite3 ".backup backup.sqlite3"`.
5. Print a QR code of the site address for the tables / counter.

## 4. Tests

```bash
python -m unittest discover -s tests -t .
```

* `test_auth.py` – registration, hashing, login rules
* `test_orders.py` – cart totals, order placement, status transitions, rider assignment, ownership rules
* `test_web.py` – full order journey over HTTP (customer → cafe → rider), CSRF, role protection

---

## 5. How this maps to your SDA report

### Layers and folders

| Layer | Folder | Responsibility |
|---|---|---|
| Presentation | `presentation/` (+ `templates/`, `static/`) | Pages and forms; no business rules, no SQL |
| Business logic | `business/` | Totals, validation, availability, status workflow, delivery assignment |
| Data access | `data_access/` | All SQL, one repository per area |
| Models | `models/` | Plain data classes + the order-status workflow table |
| Wiring | `container.py` | Composition root: builds repositories and injects them into services |

Rule of the architecture: a layer only talks to the layer directly below it. Pages call services; services call
repositories; only repositories touch SQLite.

### The six modules

| Module | Service | Repository |
|---|---|---|
| Authentication | `auth_service.py` | `user_repository.py` |
| Restaurant | `restaurant_service.py` | `restaurant_repository.py` |
| Menu | `menu_service.py` | `menu_repository.py` |
| Cart | `cart_service.py` | (kept in the user's session; priced from the DB) |
| Order | `order_service.py` | `order_repository.py` |
| Delivery | `delivery_service.py` | `delivery_repository.py` |

### Design decisions worth writing about

* **One place for the status workflow** (`models/order.py`): `ROLE_PERMISSIONS` lists exactly which role may move an
  order from which status to which. An order cannot jump from *Pending* to *Delivered*.
* **Atomic updates**: status changes are *compare-and-swap* (`UPDATE ... WHERE status = <expected>`), and order +
  items + payment are saved in one transaction. Two riders cannot accept the same delivery.
* **Prices never come from the browser**: the cart stores only item ids and quantities; totals are recalculated
  from the database. `order_items` keeps a copy of name and price so later menu edits never change history.
* **Security** (non-functional requirement): hashed passwords, CSRF tokens on every form, session cookies with
  HttpOnly/SameSite, access checks on every order (a customer only sees their own orders), safe redirects,
  escaped output.
* **Maintainability**: no SQL outside `data_access/`, no business rules in templates or routes.

### Differences from the original plan (mention these in the report)

* **Flask web app instead of Tkinter**, so customers can order from their own phones. The layered design is unchanged.
* ERD additions needed for a real cafe: `users.phone/address/restaurant_id/is_active`,
  `restaurants.phone/delivery_fee/min_order/is_open`, `menu_items.description/category`,
  `orders.subtotal/delivery_fee/delivery_address/phone/notes/created_at/updated_at`,
  `order_items.item_name`, and `payments.paid_at`.
* A delivery record is created when the order becomes *Ready for Pickup* (initially unassigned); a rider then
  accepts it. Delivery statuses: Unassigned, Assigned, Out for Delivery, Delivered, Cancelled.

## 6. Known limits (ideas for later)

* Cash on delivery only; no online card/wallet payments.
* No email/SMS: password resets are done by the owner with `manage.py`; the "new order" alert works while the
  order page is open in a browser.
* No login rate-limiting yet; riders can see the delivery address of orders that are ready for pickup.
* Built around one cafe, but the schema and code already support several restaurants.
* No live rider location or map.
