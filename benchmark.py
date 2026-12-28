# benchmark.py
import csv
import ctypes
import json
from pathlib import Path
from main import generate_website
from metrics import GenerationStats
import time




MODELS = [
    "gemma2:2b",
    "ministral-3:3b",
    "qwen3:4b",
    "gemma4:e4b",
]

with open("prompt.json", "r") as f:
    prompts = json.load(f)



    def main():
        for x in range(len(prompts)):
            WEBSITE_NAME = prompts[x]["website_name"]
            CSV_FILENAME = "bench_res.csv"
            print("=" * 60)
            print("🚀 STARTING MULTI-MODEL BENCHMARK RUN FOR WEBSITE:", WEBSITE_NAME)
            print("=" * 60 + "\n")

            results = []

            for model in MODELS:
                print("+" * 60)
                print(f"🚀 INITIATING RUN FOR: {model}")
                print("+" * 60)

                try:
                    # 1. Run generation and return GenerationStats object
                    stats = generate_website(model_name=model, promptNum=x)

                    # 2. Store success record
                    results.append(stats.to_dict(model_name=model, website_name=WEBSITE_NAME, status="SUCCESS"))
                    print(f"✅ Successfully completed metrics collection for {model}\n")

                except Exception as e:
                    # 3. Store failure record if generation fails
                    empty_stats = GenerationStats()
                    results.append(empty_stats.to_dict(
                        model_name=model,
                        website_name=WEBSITE_NAME,
                        status="FAILED"
                    ))
                    print(f"❌ Generation failed for model {model}: {e}\n")

            # 4. Batch save all results (successes + failures) to CSV after loop
            if results:
                file_path = Path(CSV_FILENAME)
                file_exists = file_path.exists()
                fieldnames = list(results[0].keys())

                with open(file_path, mode="a", newline="", encoding="utf-8") as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

                    # Write header only if file is new or empty
                    if not file_exists or file_path.stat().st_size == 0:
                        writer.writeheader()

                    writer.writerows(results)

                print(f"✅ All models processed! Saved {len(results)} row(s) to '{CSV_FILENAME}'.")
    #sleep for 15 seconds to allow Ollama server to reset
    time.sleep(15)

def sleep_pc():
    suspend = ctypes.WinDLL("PowrProf.dll", use_last_error=True).SetSuspendState
    suspend.argtypes = (ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_ubyte)
    suspend.restype = ctypes.c_ubyte

    print("Benchmark finished. Putting the PC to sleep.", flush=True)
    if not suspend(False, False, False):
        raise ctypes.WinError(ctypes.get_last_error())


if __name__ == "__main__":
    main()
    sleep_pc()
