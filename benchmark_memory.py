"""Sample memory while running the statewide accuracy benchmark."""
import os
import threading
import psutil
from benchmark_compact import main

def run():
    process = psutil.Process(os.getpid())
    stop = threading.Event()
    baseline = psutil.virtual_memory()
    peak = {"rss": 0, "system": baseline.percent}
    def sample():
        while not stop.is_set():
            peak["rss"] = max(peak["rss"], process.memory_info().rss)
            peak["system"] = max(peak["system"], psutil.virtual_memory().percent)
            stop.wait(0.05)
    worker = threading.Thread(target=sample, daemon=True)
    worker.start()
    print(f"Baseline system memory: {baseline.percent:.1f}%", flush=True)
    try:
        main()
    finally:
        stop.set()
        worker.join()
        print(f"Sampled peak Python RSS: {peak['rss']/1024**3:.2f} GiB")
        print(f"Sampled peak system memory: {peak['system']:.1f}%")

if __name__ == "__main__":
    run()
