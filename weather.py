import csv
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent
WEATHER_CSV = PROJECT_DIR / "weather.csv"
CSV_COLUMNS = [
    "datetime",
    "city",
    "weather_main",
    "weather_description",
    "temp",
    "feels_like",
    "pressure",
    "wind_speed",
]
CSV_HEADER = ",".join(CSV_COLUMNS)
DEFAULT_CITY = "Moscow"
ENV_FILE = PROJECT_DIR / ".env"
API_URL = "https://api.openweathermap.org/data/2.5/weather"


def get_api_key() -> str:
    """API_KEY из окружения, Airflow Variable или .env."""
    for name in ("API_KEY", "OPENWEATHER_API_KEY"):
        value = os.getenv(name)
        if value:
            return value.strip()

    try:
        from airflow.sdk import Variable

        for name in ("API_KEY", "OPENWEATHER_API_KEY"):
            value = Variable.get(name, default=None)
            if value:
                return str(value).strip()
    except Exception:
        pass

    load_dotenv(ENV_FILE)
    for name in ("API_KEY", "OPENWEATHER_API_KEY"):
        value = os.getenv(name)
        if value:
            return value.strip()

    raise ValueError(
        "API_KEY не задан. Укажите его в .env, переменной окружения "
        "или Airflow Variable API_KEY."
    )


def ensure_csv_file(csv_path: Path) -> None:
    """Создаёт или чинит weather.csv: заголовок всегда на отдельной строке."""
    if not csv_path.exists() or csv_path.stat().st_size == 0:
        csv_path.write_text(f"{CSV_HEADER}\n", encoding="utf-8")
        return

    text = csv_path.read_text(encoding="utf-8")
    if not text.startswith(CSV_HEADER):
        csv_path.write_text(f"{CSV_HEADER}\n", encoding="utf-8")
        return

    suffix = text[len(CSV_HEADER) :]
    if suffix and not suffix.startswith("\n"):
        csv_path.write_text(f"{CSV_HEADER}\n{suffix.lstrip()}", encoding="utf-8")


def fetch_weather(api_key: str, city: str = DEFAULT_CITY, retries: int = 3) -> dict:
    last_error: Exception | None = None

    for attempt in range(retries):
        response = requests.get(
            API_URL,
            params={"q": city, "appid": api_key.strip(), "units": "metric"},
            timeout=30,
        )
        if response.status_code == 200:
            weather_data = response.json()
            if weather_data.get("cod") != 200:
                raise ValueError(
                    f"Weather API error: {weather_data.get('message', weather_data)}"
                )
            return weather_data

        if response.status_code == 429 and attempt < retries - 1:
            time.sleep(2**attempt)
            continue

        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            if response.status_code == 401:
                raise ValueError(
                    "OpenWeatherMap вернул 401. Проверьте API_KEY в .env и выполните: "
                    "python test_api_key.py"
                ) from exc
            last_error = exc
            raise

    if last_error:
        raise last_error
    raise RuntimeError("Не удалось получить данные о погоде")


def weather_dict_to_row(weather_data: dict) -> dict[str, str | float]:
    weather = weather_data["weather"][0]
    main = weather_data["main"]
    wind = weather_data.get("wind", {})
    return {
        "datetime": datetime.fromtimestamp(
            weather_data["dt"], tz=timezone.utc
        ).isoformat(),
        "city": weather_data.get("name", ""),
        "weather_main": weather["main"],
        "weather_description": weather["description"],
        "temp": main["temp"],
        "feels_like": main["feels_like"],
        "pressure": main["pressure"],
        "wind_speed": wind.get("speed", ""),
    }


def append_weather_to_csv(
    api_key: str | None = None,
    city: str = DEFAULT_CITY,
    csv_path: Path | str = WEATHER_CSV,
) -> Path:
    """Запрашивает погоду и дописывает одну строку в weather.csv."""
    api_key = api_key or get_api_key()
    csv_path = Path(csv_path)
    ensure_csv_file(csv_path)

    weather_data = fetch_weather(api_key=api_key, city=city)
    row = weather_dict_to_row(weather_data)

    with csv_path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
        writer.writerow(row)

    return csv_path


if __name__ == "__main__":
    path = append_weather_to_csv()
    print(f"Saved row to {path}")
