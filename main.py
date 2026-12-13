import re
from itertools import count
from pathlib import Path
import ollama
import webbrowser
import sys
import json

from metrics import GenerationStats
import time


def save_screenshot(index_file_uri: str, screenshot_path: Path) -> None:
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        print("Screenshot skipped. Install Playwright with 'python -m pip install playwright' "
              "and then run 'python -m playwright install chromium'.", file=sys.stderr)
        return

    try:
        with sync_playwright() as playwright:
            with playwright.chromium.launch() as browser:
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(index_file_uri, wait_until="load")
                page.screenshot(path=screenshot_path, full_page=True)
    except (Error, OSError) as exc:
        print(f"Could not save screenshot to {screenshot_path}: {exc}", file=sys.stderr)


# =====================================================================
# THESIS VARIABLES (Tune these parameters to test different results!)
# =====================================================================

def generate_website(model_name: str,promptNum: int) -> GenerationStats:

    script_start_time = time.time()
    stats = GenerationStats()

    with open("prompt.json", "r") as f:
        prompts = json.load(f)

    html_prompt = prompts[promptNum]["html"]

    #Add the style to the design prompt
    design_prompt = (
        "\n\nDesign & Styling Requirements (apply using Tailwind CSS utility classes):\n"
        f"{prompts[promptNum]['style']}"
    )

    # =====================================================================
    # STEP 1: HTML + TAILWIND UTILITY CLASSES GENERATION
    # =====================================================================

    html_system_prompt = (
        "You are an automated web generator. You output ONLY raw HTML code styled with Tailwind CSS utility classes in class attributes. "
        "PRODUCE HTML WITH TAILWIND CSS UTILITY CLASSES ONLY. "
        "Your response MUST start exactly with <!DOCTYPE html> and end exactly with </html>. "
        "Include <head> and <body> tags. "
        "NO <style> TAGS, NO <script> TAGS, AND NO EXTERNAL CSS <link> TAGS."
        "No explanations, no markdown formatting. "
        "CRITICAL: Do NOT include the Tailwind CDN script tag, <style> tags, or <script> tags—they will be injected automatically."
        "CRITICAL: Assign a clear, unique id attribute (e.g., id=\"submit-btn\", id=\"status-msg\") to EVERY interactive element (buttons, inputs, selects) and EVERY element whose text or visibility will update dynamically. "
    )

    start_time = time.time()
    response = ollama.chat(
        model=model_name,
        think=False,
        messages=[
            {"role": "system", "content": html_system_prompt},
            {"role": "user", "content": f"{html_prompt}{design_prompt}"}
        ],
        # options={"temperature": 0.4}  # Slightly higher temp (0.3–0.5) gives better Tailwind layout/color variety
    )

    stats.html_gen_time = time.time() - start_time
    stats.add_ollama_metrics(response)
    html_output = response['message']['content']

    # =====================================================================
    # EXTRACT STRICT HTML (Ignore text before <!DOCTYPE> and after </html>)
    # =====================================================================

    html_match = re.search(r'<!DOCTYPE html>.*?</html>', html_output, re.IGNORECASE | re.DOTALL)

    if html_match:
        html_output = html_match.group(0)
    else:
        # maybe retry
        print("\n❌ VALIDATION FAILED: The model did not output a valid <!DOCTYPE html> ... </html> block.")
        raise ValueError("The model did not output a valid <!DOCTYPE html> ... </html> block.")

    print(f"1)⏱️ html + tailwind complete in {round(stats.html_gen_time, 2)} seconds.")

    # Check for inline <style> or <script> tags (SLM failed to follow constraints)
    contains_css = re.search(r'<style\b', html_output, re.IGNORECASE)
    contains_js = re.search(r'<script\b', html_output, re.IGNORECASE)
    # maybe retry
    if contains_css or contains_js:
        error_msg = []
        if contains_css:
            error_msg.append("CSS <style> tags")
        if contains_js:
            error_msg.append("JS <script> tags")
        print(f"\n❌ VALIDATION FAILED: The model injected {', '.join(error_msg)}!")
        raise ValueError(f"The model injected {', '.join(error_msg)}!")

    # =====================================================================
    # AUTO-INJECT TAILWIND PLAY CDN & SCRIPT.JS
    # =====================================================================

    # Inject Tailwind CSS v4 Play CDN right before the closing </head> tag
    if re.search(r'</head>', html_output, re.IGNORECASE):
        html_output = re.sub(
            r'(</head>)',
            r'    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>\n\1',
            html_output,
            flags=re.IGNORECASE
        )
        stats.injected_css = True

    # Inject script tag right before the closing </body> tag
    if re.search(r'</body>', html_output, re.IGNORECASE):
        html_output = re.sub(
            r'(</body>)',
            r'    <script src="script.js"></script>\n\1',
            html_output,
            flags=re.IGNORECASE
        )
        stats.injected_js = True

    # =====================================================================
    # STEP 2: JS GENERATION
    # =====================================================================

    start_time = time.time()
    js_prompt = prompts[promptNum]["js"]
    js_code = ""
    if js_prompt and js_prompt.strip():
        js_system_prompt = (
            "You are an expert web developer. Based on the provided Tailwind-styled HTML, "
            "Select elements using their exact id attributes from the HTML with document.getElementById()—never guess structural selectors like nth-child. "
            "write the JavaScript required for interactivity. "
            "When toggling visibility or visual states, toggle Tailwind CSS utility classes (such as 'hidden'). "
            "Output ONLY the javascript code inside a markdown block (```javascript ... ```). Do not include any other text."
        )

        js_response = ollama.chat(
            model=model_name,
            messages=[
                {"role": "system", "content": js_system_prompt},
                {
                    "role": "user",
                    "content": f"Original request:\n{js_prompt}\n\nHere is the generated HTML:\n```html\n{html_output}\n```\n\nGenerate the JavaScript."
                },
            ],
            think= False,
            options={"temperature": 0.1,# Test temp of 0.1 to 0.2
                     "num_predict":-1,}
        )
        stats.js_gen_time = time.time() - start_time
        stats.add_ollama_metrics(js_response)
        print(f"2)⏱️ js complete in {round(stats.js_gen_time, 2)} seconds.\n")
        print(f"✅ Total generation time: {round(stats.total_asset_gen_time, 2)} seconds.")
        raw_js_output = js_response["message"]["content"]

        match_js = re.search(r"```(?:javascript|js)\n(.*?)```", raw_js_output, re.DOTALL)
        if match_js:
            js_code = match_js.group(1).strip()
        else:
            js_code = raw_js_output.replace("```javascript", "").replace("```js", "").replace("```", "").strip()

    # =====================================================================
    # SAVING (index.html + script.js + prompt.json
    # =====================================================================

    folder_name = Path(model_name.replace(":", "_"))
    output_root = Path("outputs") / folder_name
    output_root.mkdir(parents=True, exist_ok=True)
    for i in count(1):
        output_dir = output_root / f"{prompts[promptNum]['website_name']}_{i}"
        if not output_dir.exists():
            output_dir.mkdir(parents=True, exist_ok=True)

            (output_dir / "index.html").write_text(html_output, encoding="utf-8")
            (output_dir / "script.js").write_text(js_code, encoding="utf-8")
            (output_dir / "prompt.json").write_text(json.dumps(prompts[promptNum]), encoding="utf-8")
            #open on browser
            index_file_uri = (output_dir / "index.html").resolve().as_uri()
            webbrowser.open(index_file_uri)
            break

    stats.total_runtime = time.time() - script_start_time
    save_screenshot(index_file_uri, output_dir / "screenshot.png")
    return stats


if __name__ == "__main__":
    model_name = "qwen3:4b"  # Default model for standalone execution
    promptNum = 0  # Default prompt index for standalone execution
    print(f"🚀 Initializing Tailwind request using model: {model_name}...")
    generate_website(model_name,promptNum)
