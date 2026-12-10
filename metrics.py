from dataclasses import dataclass
from datetime import datetime



@dataclass
class GenerationStats:
    # Model & Token Metrics
    model_load_time: float = 0.0
    input_token_count: int = 0
    num_generated_tokens: int = 0
    eval_duration: float = 0.0  # Time spent exclusively generating tokens
    prompt_truncated: bool = False

    # Generation & Asset Metrics
    html_gen_time: float = 0.0
    css_gen_time: float = 0.0
    js_gen_time: float = 0.0
    total_runtime: float = 0.0
    injected_css: bool = False
    injected_js: bool = False

    @property
    def total_asset_gen_time(self) -> float:
        """Automatically calculates combined HTML, CSS, and JS gen time."""
        return self.html_gen_time + self.css_gen_time + self.js_gen_time

    @property
    def tokens_per_sec(self) -> float:
        """Calculates overall token generation speed."""
        return self.num_generated_tokens / self.eval_duration if self.eval_duration > 0 else 0.0

    @property
    def seconds_per_token(self) -> float:
        """Calculates latency per token."""
        return self.eval_duration / self.num_generated_tokens if self.num_generated_tokens > 0 else 0.0

    def add_ollama_metrics(self, response: dict):
        """Extracts and accumulates metrics from an Ollama response dictionary."""
        # Ollama gives durations in nanoseconds (1s = 1e9 ns)
        self.model_load_time += response.get('load_duration', 0) / 1e9
        self.input_token_count += response.get('prompt_eval_count', 0)
        self.num_generated_tokens += response.get('eval_count', 0)
        self.eval_duration += response.get('eval_duration', 0) / 1e9

    def to_dict(self, model_name: str, website_name: str, status: str = "SUCCESS") -> dict:
        """Returns stats as a dictionary for CSV exporting."""
        return {
            "timestamp": datetime.now().isoformat(),
            "model_name": model_name,
            "status": status,
            "website_name": website_name,
            "model_load_time": round(self.model_load_time, 4),
            "input_token_count": self.input_token_count,
            "num_generated_tokens": self.num_generated_tokens,
            "eval_duration": round(self.eval_duration, 4),
            "tokens_per_sec": round(self.tokens_per_sec, 2),
            "seconds_per_token": round(self.seconds_per_token, 4),
            "html_gen_time": round(self.html_gen_time, 4),
            "css_gen_time": round(self.css_gen_time, 4),
            "js_gen_time": round(self.js_gen_time, 4),
            "total_asset_gen_time": round(self.total_asset_gen_time, 4),
            "total_runtime": round(self.total_runtime, 4),
            "prompt_truncated": self.prompt_truncated,
            "injected_css": self.injected_css,
            "injected_js": self.injected_js,
        }