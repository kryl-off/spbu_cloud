import json
import logging
import os
import time

import pika

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [CONSUMER] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
EXCHANGE_NAME = "calc_exchange"
QUEUE_NAME = "calc_queue"
DLX_NAME = "dlx_exchange"
DLQ_NAME = "calc_dlq"
DLQ_ROUTING_KEY = "dlq"
ROUTING_KEYS = ["calc.add", "calc.sub", "calc.mul", "calc.div"]


def calculate(op: str, a: float, b: float) -> float:
    if op == "add":
        return a + b
    if op == "sub":
        return a - b
    if op == "mul":
        return a * b
    if op == "div":
        if b == 0:
            raise ZeroDivisionError("Division by zero")
        return round(a / b, 4)
    raise ValueError(f"Unsupported operation: {op}")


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


def setup_topology(channel: pika.adapters.blocking_connection.BlockingChannel) -> None:
    channel.exchange_declare(exchange=DLX_NAME, exchange_type="direct", durable=True)
    channel.queue_declare(queue=DLQ_NAME, durable=True)
    channel.queue_bind(exchange=DLX_NAME, queue=DLQ_NAME, routing_key=DLQ_ROUTING_KEY)

    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="direct", durable=True)
    channel.queue_declare(
        queue=QUEUE_NAME,
        durable=True,
        arguments={
            "x-dead-letter-exchange": DLX_NAME,
            "x-dead-letter-routing-key": DLQ_ROUTING_KEY,
        },
    )
    for key in ROUTING_KEYS:
        channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME, routing_key=key)


def on_message(channel, method, properties, body: bytes) -> None:
    try:
        payload = json.loads(body.decode("utf-8"))
        task_id = payload["id"]
        op = payload["op"]
        a = payload["a"]
        b = payload["b"]
        result = calculate(op, a, b)
        logger.info("Task #%s [%s]: %s %s %s = %s", task_id, method.routing_key, a, op, b, result)
        channel.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as exc:
        logger.error(
            "Failed processing [%s] body=%s error=%s -> rejecting to DLQ (%s)",
            method.routing_key,
            body.decode("utf-8", errors="replace"),
            exc,
            DLQ_NAME,
        )
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def main() -> None:
    connection = connect()
    channel = connection.channel()
    setup_topology(channel)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=on_message)
    logger.info("Waiting for messages on queue '%s' (DLQ: '%s')", QUEUE_NAME, DLQ_NAME)
    channel.start_consuming()


if __name__ == "__main__":
    main()
