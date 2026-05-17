import os
import sys
from pathlib import Path

import pendulum
from airflow.sdk import dag, task

PROJECT_ROOT = Path(os.environ.get("MLOPS_ROOT", Path(__file__).resolve().parents[1]))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _chdir_to_project() -> None:
    os.chdir(PROJECT_ROOT)


@dag(
    dag_id="weather_pipeline",
    description="Каждую минуту запрашивает погоду в Москве и пишет строку в weather.csv",
    schedule="* * * * *",
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=["weather", "mlops"],
)
def weather_pipeline():
    @task
    def fetch_and_save_weather() -> str:
        _chdir_to_project()
        from weather import append_weather_to_csv

        csv_path = append_weather_to_csv()
        return str(csv_path)

    fetch_and_save_weather()


weather_pipeline()
