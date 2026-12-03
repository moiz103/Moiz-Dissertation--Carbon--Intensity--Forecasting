import sys

from src import train

if __name__ == "__main__":
    data = train.load()
    for step in sys.argv[1:] or ["naive", "sarimax", "xgb", "lstm", "report"]:
        print(f"== {step}", flush=True)
        train.STEPS[step](*data)
