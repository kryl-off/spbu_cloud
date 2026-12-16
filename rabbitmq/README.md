# Приложение с RabbitMQ


- **Producer** ([producer/producer.py](producer/producer.py)) — раз в 2 секунды отправляет задачи на вычисление в exchange `calc_exchange` с routing key `calc.add`, `calc.sub`, `calc.mul` или `calc.div`. Иногда специально подкидывает деление на ноль, чтобы было видно работу DLQ.
- **Consumer** ([consumer/consumer.py](consumer/consumer.py)) — слушает очередь `calc_queue`, считает результат и пишет в лог. Если операция падает (например, деление на ноль), сообщение отклоняется через `basic_nack(..., requeue=False)` и улетает в очередь `calc_dlq` через `dlx_exchange`.

## Запуск

```sh
cd rabbitmq
docker compose up --build -d
```

## Проверка

Смотрим логи продюсера и консюмера — там будут обычные вычисления и ошибки с отправкой в DLQ:

```sh
docker compose logs -f producer consumer
```

Проверяем, что сообщения реально копятся в `calc_dlq`:

```sh
docker exec rabbitmq rabbitmqctl list_queues name messages
```

Веб-интерфейс RabbitMQ открывается на `http://localhost:15672` (логин и пароль по умолчанию `guest` / `guest`).

## Остановка

```sh
docker compose down
```
