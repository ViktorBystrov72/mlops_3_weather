# MLOps: погода в Москве (OpenWeather + Airflow)

## Запуск

```bash
cp .env-example .env 

source .venv/bin/activate
pip install -r requirements.txt

docker compose up -d --build
```

UI: http://localhost:8080 — admin / admin


## Если ошибки с Api key
Можно запросить новый ключ добавить его в енв и перезапустить сервис командой ниже
```bash
docker compose up -d --force-recreate
```

## Полный сброс Airflow

```bash
docker compose down -v
docker volume rm mlops_3_weather_airflow-data 2>/dev/null || true
docker compose up --build
```
