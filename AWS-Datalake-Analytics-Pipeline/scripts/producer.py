import json
import random
import uuid
from datetime import datetime, timedelta, timezone
import boto3

STREAM_NAME = "ecommerce-orders-stream"
REGION = "eu-west-2"
TOTAL_EVENTS = 500

CATEGORIES = {
    "Electronics": [
        ("Wireless Earbuds", 49.99),
        ("Mechanical Keyboard", 89.50),
        ("USB-C Hub", 34.99),
        ("27-inch Monitor", 249.00),
    ],
    "Home & Kitchen": [
        ("Air Fryer 5L", 79.99),
        ("Coffee Grinder", 42.00),
        ("Cast Iron Skillet", 38.50),
    ],
    "Apparel": [
        ("Waterproof Jacket", 64.99),
        ("Running Trainers", 95.00),
        ("Merino Wool Beanie", 22.00),
    ],
    "Fitness": [
        ("Adjustable Dumbbells", 129.99),
        ("Yoga Mat", 28.00),
        ("Resistance Band Set", 19.99),
    ],
}

CITIES = ["Bristol", "London", "Manchester", "Birmingham", "Leeds", "Edinburgh", "Cardiff"]
STATUSES = ["COMPLETED", "COMPLETED", "COMPLETED", "COMPLETED", "CANCELLED", "REFUNDED"]
PAYMENT_METHODS = ["CARD", "APPLE_PAY", "PAYPAL", "KLARNA"]


def generate_clean_record(now):
    category = random.choice(list(CATEGORIES.keys()))
    product_name, base_price = random.choice(CATEGORIES[category])
    days_ago = random.randint(0, 13)
    seconds_offset = random.randint(0, 86399)
    order_time = now - timedelta(days=days_ago, seconds=seconds_offset)

    return {
        "order_id": f"ORD-{uuid.uuid4().hex[:10].upper()}",
        "customer_id": f"CUST-{random.randint(1000, 1180)}",
        "order_timestamp": order_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "category": category,
        "product_name": product_name,
        "quantity": random.randint(1, 4),
        "unit_price": base_price,
        "currency": "GBP",
        "city": random.choice(CITIES),
        "status": random.choice(STATUSES),
        "payment_method": random.choice(PAYMENT_METHODS),
    }


def main():
    kinesis = boto3.client("kinesis", region_name=REGION)
    now = datetime.now(timezone.utc)
    records = []
    clean_pool = []

    stats = {"clean": 0, "duplicates": 0, "null_customer": 0, "invalid_price": 0, "messy_casing": 0}

    for _ in range(TOTAL_EVENTS):
        roll = random.random()

        if roll < 0.04 and clean_pool:
            # Inject exact duplicate order_id
            rec = dict(random.choice(clean_pool))
            stats["duplicates"] += 1
        elif roll < 0.08:
            # Inject missing customer_id
            rec = generate_clean_record(now)
            rec["customer_id"] = None
            stats["null_customer"] += 1
        elif roll < 0.12:
            # Inject invalid negative/zero price
            rec = generate_clean_record(now)
            rec["unit_price"] = random.choice([-15.00, 0.0])
            stats["invalid_price"] += 1
        else:
            rec = generate_clean_record(now)
            if random.random() < 0.15:
                # Inject inconsistent casing/whitespace for Silver standardization
                rec["category"] = f"  {rec['category'].lower()} "
                rec["city"] = rec["city"].upper()
                stats["messy_casing"] += 1
            else:
                stats["clean"] += 1
            clean_pool.append(rec)

        # CRITICAL: Append '\n' so Firehose outputs valid newline-delimited JSON (NDJSON)
        payload = (json.dumps(rec) + "\n").encode("utf-8")
        records.append({
            "Data": payload,
            "PartitionKey": rec["order_id"],
        })

    # Send in batches of 50 (Kinesis put_records supports up to 500 per call)
    sent = 0
    failed = 0
    for i in range(0, len(records), 50):
        batch = records[i : i + 50]
        response = kinesis.put_records(StreamName=STREAM_NAME, Records=batch)
        failed += response["FailedRecordCount"]
        sent += len(batch) - response["FailedRecordCount"]

    print(f"Streamed {sent} records to '{STREAM_NAME}' (Failed: {failed})")
    print("Injected Data Profile:", json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()