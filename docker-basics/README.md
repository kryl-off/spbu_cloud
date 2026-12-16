# Основы контейнеризации

Сделал небольшое приложение для заметок из двух контейнеров:

- `db` ([db/Dockerfile](db/Dockerfile)) — PostgreSQL с таблицей `notes` и стартовой записью из [db/init.sql](db/init.sql). Данные вынесены в том `pgdata`, чтобы не терялись при перезапуске.
- `api` ([api/Dockerfile](api/Dockerfile)) — простой Flask API ([api/app.py](api/app.py)), который ходит в базу по имени сервиса `db` внутри сети Docker.

## Запуск

```sh
cd docker-basics
docker compose up --build -d
```

## Проверка

Смотрим, что уже лежит в базе, и добавляем новую заметку через API:

```sh
curl http://localhost:8080/notes
curl -X POST http://localhost:8080/notes \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello from Docker"}'
```

Заодно можно глянуть напрямую в таблицу:

```sh
docker compose exec db psql -U notes -d notes -c 'TABLE notes;'
```

Перезапускаем контейнеры и проверяем, что данные на месте:

```sh
docker compose restart
curl http://localhost:8080/notes
```

## Остановка

```sh
docker compose down
```
