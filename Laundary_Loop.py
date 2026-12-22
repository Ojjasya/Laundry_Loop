# ========== PERSON 1: Part A - Customers and Services ==========
import csv
import json
from datetime import date, timedelta
PIN = "1234"
STAGES = ["Received", "Washing", "Drying", "Ironing", "Ready", "Out for Delivery", "Delivered"]

class Customer:
    def __init__(self, cid, name, phone, email, address):
        self.cid, self.name, self.phone, self.email, self.address = cid, name, phone, email, address

    def row(self):
        return [self.cid, self.name, self.phone, self.email, self.address]

class Service:
    def __init__(self, sid, name, category, price, days):
        self.sid, self.name, self.category = sid, name, category
        self.price = float(price)
        self.days = int(days)

    def row(self):
        return [self.sid, self.name, self.category, str(self.price), str(self.days)]

customers = {}
services = {}
orders = {}
garments = {"Shirts": 0, "Trousers": 0, "Dresses": 30, "Bedsheets": 0, "Jackets": 50}

def choose(title, options):
    print("\n-----", title, "-----")
    for i in range(len(options)):
        print(f"{i + 1}. {options[i]}")
    number = int(input("Enter number: "))
    if number < 1 or number > len(options):
        raise ValueError("Wrong number")
    return options[number - 1]

def input_customer(cid):
    name = input("Name: ")
    phone = input("Contact number: ")
    if len(phone) != 10 or not phone.isdigit():
        raise ValueError("Contact number must be 10 digits")
    email = input("Email ID: ")
    if "@" not in email:
        raise ValueError("Invalid email ID")
    address = input("Address: ")
    customers[cid] = Customer(cid, name, phone, email, address)

def input_service(sid):
    name = input("Service name: ")
    category = input("Category: ")
    price = float(input("Price per item: "))
    days = int(input("Turnaround days: "))
    if price <= 0 or days < 0:
        raise ValueError("Invalid price or days")
    services[sid] = Service(sid, name, category, price, days)

def is_used(key, value):
    for order in orders.values():
        if key == "customer" and order["customer"] == value:
            return True
        for item in order["items"]:
            if key == "sid" and item["sid"] == value:
                return True
    return False

def manage(title, records, input_details, key):
    action = choose(title, ["Add", "Show all", "Search", "Update", "Delete", "Back"])
    if action == "Show all":
        for record in records.values():
            print(" | ".join(record.row()))
    elif action != "Back":
        code = input("ID: ")
        if action == "Add":
            if code == "" or code in records:
                raise ValueError("ID is empty or already exists")
            input_details(code)
        elif action == "Search":
            print(" | ".join(records[code].row()))
        elif action == "Update":
            print("Old:", " | ".join(records[code].row()))
            input_details(code)
        elif action == "Delete":
            if is_used(key, code):
                raise ValueError("Cannot delete, it is used in an order")
            del records[code]
        save()

def manage_garments():
    show("Special-care charge per item", garments)
    name = input("Category to add or change (Enter to skip): ").title()
    if name != "":
        charge = float(input("Charge: "))
        if charge < 0:
            raise ValueError("Charge cannot be negative")
        garments[name] = charge
        save()

# ========== PERSON 2: Part B - Orders, Delivery and Billing ==========
def bill(order):
    charges, care, count = 0, 0, 0
    for item in order["items"]:
        charges += item["qty"] * item["price"]
        care += item["qty"] * item["care"]
        count += item["qty"]
    discount = (charges + care) * 0.10 if count >= 10 else 0
    return charges, care, discount, charges + care - discount

def paid(order):
    total = 0
    for payment in order["payments"]:
        total += payment["amount"]
    return total

def payment_status(order):
    balance = bill(order)[3] - paid(order)
    if balance < 0:
        return "Refund due"
    if balance == 0:
        return "Paid"
    if paid(order) > 0:
        return "Partly paid"
    return "Unpaid"

def input_quantity():
    qty = int(input("Quantity: "))
    if qty <= 0:
        raise ValueError("Quantity must be positive")
    return qty

def new_order():
    oid = input("Order ID: ")
    if oid == "" or oid in orders:
        raise ValueError("Order ID is empty or already used")
    cid = input("Customer ID: ")
    if cid not in customers:
        raise ValueError("Customer is not registered")
    when = input("Order date YYYY-MM-DD (Enter for today): ") or str(date.today())
    start = date.fromisoformat(when)
    items = []
    days = 0
    more = "y"
    while more == "y":
        garment = choose("GARMENT", list(garments))
        for s in services.values():
            print(s.sid, "-", s.name, "- Rs", s.price)
        service = services[input("Service ID: ")]
        qty = input_quantity()
        note = input("Special instructions: ")
        items.append({"garment": garment, "qty": qty, "sid": service.sid, "service": service.name,
                      "price": service.price, "care": garments[garment], "note": note})
        days = max(days, service.days)
        more = input("Add another garment? (y/n): ").lower()
    orders[oid] = {"customer": cid, "date": str(start), "due": str(start + timedelta(days=days)),
                   "status": "Received", "items": items, "payments": [], "delivery": {},
                   "delivered_on": ""}
    save()
    receipt(oid)

def update_status():
    order = orders[input("Order ID: ")]
    if order["status"] == "Delivered" and input("Staff PIN: ") != PIN:
        raise ValueError("Delivered order needs an authorised correction")
    order["status"] = choose("NEW STATUS", STAGES)
    order["delivered_on"] = ""
    if order["status"] == "Delivered":
        order["delivered_on"] = str(date.today())
    elif order["delivery"].get("status") == "Delivered":
        order["delivery"] = {}
    save()

def edit_quantity():
    order = orders[input("Order ID: ")]
    if STAGES.index(order["status"]) >= STAGES.index("Ready"):
        raise ValueError("Processing is already completed")
    if input("Staff PIN: ") != PIN:
        raise ValueError("Wrong PIN")
    for item in order["items"]:
        print(item["garment"], "-", item["service"], "- current quantity", item["qty"])
        if input("Change this? (y/n): ").lower() == "y":
            item["qty"] = input_quantity()
    save()

def delivery():
    order = orders[input("Order ID: ")]
    if order["status"] not in ["Ready", "Out for Delivery"]:
        raise ValueError("Order is not ready for delivery")
    did = input("Delivery ID: ")
    when = str(date.fromisoformat(input("Delivery date YYYY-MM-DD: ")))
    if when < order["date"]:
        raise ValueError("Delivery date is before the order date")
    person = input("Delivery person: ")
    status = choose("DELIVERY STATUS", ["Out for Delivery", "Delivered"])
    order["delivery"] = {"id": did, "date": when, "person": person, "status": status}
    order["status"] = status
    if status == "Delivered":
        order["delivered_on"] = when
    save()

def payment():
    order = orders[input("Order ID: ")]
    balance = bill(order)[3] - paid(order)
    print("Balance: Rs", balance)
    amount = float(input("Amount: "))
    if amount <= 0 or amount > balance:
        raise ValueError("Invalid amount")
    method = choose("METHOD", ["Cash", "UPI", "Card"])
    order["payments"].append({"amount": amount, "method": method, "date": str(date.today())})
    save()

def receipt(oid):
    order = orders[oid]
    charges, care, discount, total = bill(order)
    print("\n========== RECEIPT", oid, "==========")
    print("Customer:", customers[order["customer"]].name)
    print("Order date:", order["date"], " Delivery date:", order["due"])
    print("Status:", order["status"])
    for item in order["items"]:
        print(item["garment"], "x", item["qty"], "-", item["service"],
              "- Rs", item["qty"] * item["price"], item["note"])
    print("Charges:", charges, " Special care:", care, " Discount:", discount)
    print("TOTAL: Rs", total)
    print("Paid: Rs", paid(order), "-", payment_status(order))
    for p in order["payments"]:
        print("  ", p["date"], p["method"], p["amount"])

def order_menu():
    actions = {"New order": new_order, "Update status": update_status,
               "Edit quantity": edit_quantity, "Delivery": delivery, "Payment": payment,
               "Receipt": lambda: receipt(input("Order ID: "))}
    choice = choose("ORDERS", list(actions) + ["Back"])
    if choice != "Back":
        actions[choice]()

# ========== PERSON 3: Part C - Analytics ==========
def add(totals, key, value):
    totals[key] = totals.get(key, 0) + value

def show(title, totals):
    print("\n" + title)
    for key in totals:
        print("  ", key, ":", totals[key])

def analytics():
    processed = ready = delivered = revenue = 0
    service_count, garment_count, customer_count = {}, {}, {}
    day_orders, day_money, month_orders, month_money = {}, {}, {}, {}
    on_time, late = {}, {}
    delayed, times = [], []
    for oid, order in orders.items():
        total = bill(order)[3]
        revenue += total
        done = STAGES.index(order["status"]) >= STAGES.index("Ready")
        processed += done
        ready += order["status"] == "Ready"
        delivered += order["status"] == "Delivered"
        add(customer_count, order["customer"], 1)
        for item in order["items"]:
            add(service_count, item["service"], 1)
            if done:
                add(garment_count, item["garment"], item["qty"])
        add(day_orders, order["date"], 1)
        add(day_money, order["date"], total)
        add(month_orders, order["date"][:7], 1)
        add(month_money, order["date"][:7], total)
        finished = order["delivered_on"] or str(date.today())
        if finished > order["due"]:
            delayed.append(oid)
        if order["delivered_on"]:
            gap = date.fromisoformat(order["delivered_on"]) - date.fromisoformat(order["date"])
            times.append(gap.days)
        trip = order["delivery"]
        if trip and trip["status"] == "Delivered":
            result = late if trip["date"] > order["due"] else on_time
            add(result, trip["person"], 1)

    print("\nReceived:", len(orders), " Processed:", processed, " Ready:", ready,
          " Delivered:", delivered, " Pending:", len(orders) - delivered)
    top = sorted(service_count, key=lambda name: service_count[name], reverse=True)[:3]
    print("Top 3 services:", ", ".join(top))
    show("Garments processed", garment_count)
    print("\nTotal revenue: Rs", revenue)
    if orders:
        print("Average order value: Rs", round(revenue / len(orders), 2))
        most = max(customer_count.values())
        for cid in customer_count:
            if customer_count[cid] == most:
                print("Top customer:", customers[cid].name, "with", most, "order(s)")
    if times:
        print("Average turnaround:", round(sum(times) / len(times), 2), "days")
    print("Delayed orders:", ", ".join(delayed))
    show("On-time deliveries by person", on_time)
    show("Late deliveries by person", late)
    show("Orders per day", day_orders)
    show("Revenue per day", day_money)
    show("Orders per month", month_orders)
    show("Revenue per month", month_money)

# ========== PERSON 4: Part D - Reports and Data Management ==========
def save():
    for filename, records in [("customers.csv", customers), ("services.csv", services)]:
        with open(filename, "w", newline="") as file:
            writer = csv.writer(file)
            for record in records.values():
                writer.writerow(record.row())
    with open("records.json", "w") as file:
        json.dump({"orders": orders, "garments": garments}, file, indent=4)

def read_csv(filename, records, kind):
    try:
        with open(filename, newline="") as file:
            for row in csv.reader(file):
                records[row[0]] = kind(*row)
    except FileNotFoundError:
        pass

def load():
    read_csv("customers.csv", customers, Customer)
    read_csv("services.csv", services, Service)
    if not services:
        services["S1"] = Service("S1", "Washing", "Regular", 20, 2)
        services["S2"] = Service("S2", "Dry Cleaning", "Premium", 100, 3)
        services["S3"] = Service("S3", "Ironing", "Regular", 10, 1)
        services["S4"] = Service("S4", "Express Service", "Express", 60, 0)
    try:
        with open("records.json") as file:
            data = json.load(file)
            orders.update(data["orders"])
            garments.update(data["garments"])
    except FileNotFoundError:
        pass

def pending_report():
    pending = filter(lambda oid: orders[oid]["status"] != "Delivered", orders)
    print("\nPending orders:", ", ".join(pending))
    print("Deliveries:")
    for oid, order in orders.items():
        trip = order["delivery"]
        if trip:
            print("  ", trip["id"], oid, trip["date"], trip["person"], trip["status"])

def reports():
    choice = choose("REPORTS", ["Customer history", "Billing", "Service revenue and garments",
                                "Pending orders and deliveries", "Overall", "Back"])
    if choice == "Customer history":
        cid = input("Customer ID: ")
        for oid, order in orders.items():
            if order["customer"] == cid:
                print(oid, order["date"], order["status"], "Rs", bill(order)[3])
    elif choice == "Billing":
        for oid, order in orders.items():
            print(oid, "Rs", bill(order)[3], payment_status(order))
    elif choice == "Service revenue and garments":
        money, count = {}, {}
        for order in orders.values():
            for item in order["items"]:
                add(money, item["service"], item["qty"] * (item["price"] + item["care"]))
                add(count, item["garment"], item["qty"])
        show("Revenue by service (before discount)", money)
        show("Garments by category", count)
    elif choice == "Pending orders and deliveries":
        pending_report()
    elif choice == "Overall":
        print("\nTotal customers:", len(customers))
        analytics()
        pending_report()

def main():
    load()
    while True:
        try:
            choice = choose("LAUNDRYLOOP", ["Customers", "Services", "Garments", "Orders",
                                            "Analytics", "Reports", "Exit"])
            if choice == "Customers":
                manage("CUSTOMERS", customers, input_customer, "customer")
            elif choice == "Services":
                manage("SERVICES", services, input_service, "sid")
            elif choice == "Garments":
                manage_garments()
            elif choice == "Orders":
                order_menu()
            elif choice == "Analytics":
                analytics()
            elif choice == "Reports":
                reports()
            else:
                break
        except KeyError:
            print("Error: ID not found")
        except ValueError as error:
            print("Error:", error)

if __name__ == "__main__":
    main()