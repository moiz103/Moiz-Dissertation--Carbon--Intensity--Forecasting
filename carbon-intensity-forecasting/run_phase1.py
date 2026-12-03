import time

from src.data import build_dataset, fetch_carbon_api, fetch_neso, fetch_weather

if __name__ == "__main__":
    t = time.time()
    fetch_neso.run()
    fetch_carbon_api.run()
    fetch_weather.run()
    build_dataset.run()
    print(f"Phase 1 finished in {(time.time() - t) / 60:.1f} min")
