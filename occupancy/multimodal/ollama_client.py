"""A Qwen-VL model served by the university's Ollama server, with the same interface as qwen.Qwen.

Chosen by qwen.load_model() when OLLAMA_URL is set, in the environment or in the .env at the repo
root (outside git: the server is private). Needs only requests and Pillow, so the grounding
experiment runs on a machine without torch.

    OLLAMA_URL=https://...          # required
    OLLAMA_MODEL=qwen3.8-27b        # the tag exactly as `GET $OLLAMA_URL/api/tags` lists it
    OLLAMA_API_KEY=...              # optional, sent as a bearer token
    OLLAMA_CA_BUNDLE=caddy-root.crt # optional: the root certificate of a private HTTPS authority
"""
import base64
import io
import math
import os
import time
from pathlib import Path

import requests

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
DEFAULT_MODEL = "qwen3.8-27b"
TIMEOUT_S = 600          # a grounding tile takes ~40 s on the team's GPU; leave room for a busy server
RETRIES = 4
TOP_LOGPROBS = 20        # enough to find "yes" and "no" among the first token's alternatives


def load_env(path=None):
    """KEY=VALUE lines of .env into os.environ, without overriding what is already set."""
    path = path or ENV_FILE
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


class Ollama:
    def __init__(self, url, model=DEFAULT_MODEL, api_key=None, ca_bundle=None):
        self.url = url.rstrip("/") + "/api/chat"
        self.model = self.model_name = model
        self.session = requests.Session()
        if ca_bundle:  # never verify=False: the images show identifiable people
            self.session.verify = ca_bundle
        if api_key:
            self.session.headers["Authorization"] = f"Bearer {api_key}"
        self.think = False     # dropped if the model does not accept the option
        self.warned_no_logprobs = False

    def _chat(self, image, prompt, **extra):
        from qwen import fit  # the same resizing as the local model, so both see the same pixels
        buffer = io.BytesIO()
        fit(image).save(buffer, format="JPEG", quality=95)
        body = {"model": self.model, "stream": False,
                "messages": [{"role": "user", "content": prompt,
                              "images": [base64.b64encode(buffer.getvalue()).decode()]}],
                "options": {"temperature": 0, "seed": 0}, **extra}  # greedy, so runs are repeatable
        if self.think is not None:
            body["think"] = self.think
        for attempt in range(RETRIES):
            try:
                response = self.session.post(self.url, json=body, timeout=TIMEOUT_S)
            except requests.RequestException as error:
                if attempt == RETRIES - 1:
                    raise RuntimeError(f"Ollama at {self.url} unreachable: {error}") from None
            else:
                if response.ok:
                    return response.json()
                if response.status_code == 400 and "think" in response.text and "think" in body:
                    self.think = None
                    body.pop("think")
                    continue
                if response.status_code < 500 or attempt == RETRIES - 1:
                    raise RuntimeError(f"Ollama answered {response.status_code}: {response.text}")
            time.sleep(5 * 2 ** attempt)

    def ask(self, image, prompt, max_new_tokens=1024):
        """The model's text answer about one image."""
        reply = self._chat(image, prompt, options={"temperature": 0, "seed": 0, "num_predict": max_new_tokens})
        return reply["message"]["content"].strip()

    def probability_yes(self, image, prompt):
        """P(yes) from the first answer token, normalised over yes and no, like the local model.

        Falls back to 1 or 0 from the text when the server does not return log-probabilities.
        """
        reply = self._chat(image, prompt, logprobs=True, top_logprobs=TOP_LOGPROBS,
                           options={"temperature": 0, "seed": 0, "num_predict": 1})
        first = (reply.get("logprobs") or [None])[0]
        if first:
            yes, no = [], []
            for candidate in first.get("top_logprobs") or [first]:
                word = candidate["token"].strip().lower()
                (yes if word == "yes" else no if word == "no" else []).append(candidate["logprob"])
            if not yes and no:
                return 0.0
            if yes and not no:
                return 1.0
            if yes and no:
                return 1 / (1 + sum(map(math.exp, no)) / sum(map(math.exp, yes)))
        if not self.warned_no_logprobs:
            print("Ollama returned no log-probabilities: P(yes) is 0 or 1 from the text answer.")
            self.warned_no_logprobs = True
        return 1.0 if reply["message"]["content"].strip().lower().startswith("yes") else 0.0

    def reset_vram(self):
        pass

    def vram_peak_mb(self):
        return None  # the memory is the server's
