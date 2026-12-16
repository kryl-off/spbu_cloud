import json
import logging
import os
import random
import time
from datetime import datetime, timezone

import pika

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [PRODUCER] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
EXCHANGE_NAME = "calc_exchange"
INTERVAL_SECONDS = float(os.environ.get("INTERVAL_SECONDS", "2"))

OPERATIONS = ["add", "sub", "mul", "div"]


def connect() -> pika.BlockingConnection:
    while True:
        try:
            params = pika.ConnectionParameters(host=RABBITMQ_HOST, heartbeat=30)
            connection = pika.BlockingConnection(params)
            logger.info("Connected to RabbitMQ at %s", RABBITMQ_HOST)
            return connection
        except pika.exceptions.AMQPConnectionError as exc:
            logger.warning("RabbitMQ unavailable (%s), retrying in 2s...", exc)
            time.sleep(2)


def main() -> None:
    connection = connect()
    channel = connection.channel()
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="direct", durable=True)

    task_id = 1
    while True:
        op = random.choice(OPERATIONS)
        a = random.randint(1, 20)
        # Periodically generate division by zero to demonstrate DLQ routing
        b = 0 if op == "div" and random.random() < 0.5 else random.randint(1, 10)
        routing_key = f"calc.{op}"

        payload = {
            "id": task_id,
            "op": op,
            "a": a,
            "b": b,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        try:
            channel.basic_publish(
                exchange=EXCHANGE_NAME,
                routing_key=routing_key,
                body=json.dumps(payload).encode("utf-8"),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,
                ),
            )
            logger.info("Sent task #%d (%s): %s %s %s", task_id, routing_key, a, op, b)
            task_id += 1
        except pika.exceptions.AMQPConnectionError:
            logger.warning("Connection lost, reconnecting...")
            connection = connect()
            channel = connection.channel()
            channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="direct", durable=True)

        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
