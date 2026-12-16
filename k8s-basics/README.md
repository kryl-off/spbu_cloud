# Базовые возможности Kubernetes


- **Backend** ([backend/app.py](backend/app.py)) — небольшой HTTP-сервер на Python, слушает внутренний порт `8080` и отвечает JSON с именем пода, путём и временем. Крутится в 3 репликах, наружу не торчит (сервис `ClusterIP`).
- **Frontend** ([frontend/nginx.conf](frontend/nginx.conf)) — nginx на порту `80`, проксирует все запросы на `http://backend-service:8080`. Выставлен наружу через сервис типа `LoadBalancer`.

## Сборка образов

Для Minikube сначала переключаемся на его Docker daemon и собираем оба образа:

```sh
eval $(minikube docker-env)
docker build -t dz-backend:latest ./backend
docker build -t dz-frontend:latest ./frontend
```

Если используется Kind:

```sh
docker build -t dz-backend:latest ./backend
docker build -t dz-frontend:latest ./frontend
kind load docker-image dz-backend:latest
kind load docker-image dz-frontend:latest
```

Для Kubernetes в Docker Desktop достаточно обычного `docker build`.

## Запуск

Применяем все манифесты из папки `k8s/`:

```sh
kubectl apply -f k8s/
```

Смотрим, что всё поднялось:

```sh
kubectl get deployments
kubectl get pods -o wide
kubectl get services
```

## Проверка

Если используется Minikube, в отдельном терминале поднимаем туннель, чтобы сервис `frontend-service` получил внешний IP:

```sh
minikube tunnel
```

Дальше отправляем несколько запросов на внешний IP (в поле `pod` будут чередоваться имена реплик backend):

```sh
for i in {1..6}; do
  curl -s http://<EXTERNAL-IP>/
  echo
done
```

Если внешний IP висит в `<pending>`, можно проверить локально через `port-forward`:

```sh
kubectl port-forward service/frontend-service 8080:80
```

И в другом терминале:

```sh
for i in {1..6}; do
  curl -s http://localhost:8080/
  echo
done
```

## Удаление

```sh
kubectl delete -f k8s/
```
