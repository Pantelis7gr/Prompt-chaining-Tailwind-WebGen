# Local SLM Tailwind Website Generator

A local benchmarking pipeline that asks Ollama models to generate Tailwind CSS websites and accompanying JavaScript. Generated pages, prompts, and performance metrics are saved automatically for comparison.

## Features

- Generates HTML and JavaScript from a JSON prompt catalog.
- Uses Tailwind CSS through the Tailwind browser Play CDN.
- Selects elements by explicit `id` attributes for model-generated JavaScript.
- Opens each generated page in the default browser.
- Saves a full-page `screenshot.png` for each standalone and benchmark generation using a 1440 × 900 viewport.
- Writes one complete output folder per generation.
- Benchmarks multiple Ollama models and records timing and token metrics in CSV format.
- Includes 125 generated pages and 41 recorded benchmark results in the existing `outputs/` and `bench_res.csv` data.

## How It Works

1. `main.py` loads a prompt from `prompt.json`.
2. The HTML prompt and design requirements are sent to an Ollama model.
3. The response is validated as a complete `<html>` document and checked for injected `<style>` or `<script>` tags.
4. Tailwind's browser CDN and `script.js` are injected into the document head and body.
5. A JavaScript prompt instructs the model to add interactivity based on the generated HTML.
6. The generated files are stored under `outputs/<model>/<website>_<run>/`.

## Project Structure

```text
.
|-- main.py          # Standalone website generation pipeline
|-- benchmark.py     # Multi-model and multi-prompt benchmark runner
|-- metrics.py       # Ollama timing and token metrics
|-- prompt.json      # Website specifications and design requirements
|-- bench_res.csv    # Benchmark history
`-- outputs/
    `-- <model>/
        `-- <website>_<run>/
            |-- index.html
            |-- script.js
            |-- prompt.json
            `-- screenshot.png
```

## Requirements

- Windows
- Python 3.13
- Ollama running locally
- At least one Ollama model available
- Internet access for the Tailwind browser CDN

Install the Python dependencies and the Chromium browser used for screenshots:

```powershell
python -m pip install ollama playwright
python -m playwright install chromium
```

If screenshot capture fails, the generator prints a warning and keeps the generated site. Benchmark runtime excludes screenshot capture.

## Setup

Clone the repository or open the project directory, then activate the included virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

If script execution is blocked:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Start Ollama and confirm that your chosen model is installed:

```powershell
ollama serve
ollama list
```

Pull a model if needed:

```powershell
ollama pull qwen3:4b
```

## Generate One Website

The default standalone configuration is defined in `main.py`:

```python
model_name = "qwen3:4b"
promptNum = 0
```

Run a generation:

```powershell
python main.py
```

Change `model_name` to an installed Ollama model and `promptNum` to an index in `prompt.json`.

## Run the Benchmark

Edit the `MODELS` list in `benchmark.py`, then run:

```powershell
python benchmark.py
```

The benchmark iterates through every prompt in `prompt.json`, appends a result row to `bench_res.csv`, and creates the generated files under `outputs/`.

## Prompt Format

Each entry in `prompt.json` accepts the following fields:

```json
{
  "website_name": "Example Dashboard",
  "html": "Describe the required page structure and content.",
  "style": "Describe the visual design and responsive requirements.",
  "js": "Describe the required interactions."
}
```

The HTML and JavaScript prompts are sent separately. The `style` text is appended to the HTML generation request.

## Metrics

`bench_res.csv` contains generation results and performance data, including:

- Model name and target website
- Success or failure status
- Model load time
- Input and generated token counts
- Evaluation duration
- Tokens per second and seconds per token
- HTML, JavaScript, asset, and total runtime
- Tailwind and JavaScript injection status

## Viewing Generated Pages

Open any generated page directly:

```text
outputs\<model>\<website>_<run>\index.html
```

The local HTML file loads Tailwind from the browser CDN and JavaScript from the adjacent `script.js` file.
