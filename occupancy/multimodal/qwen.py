"""Qwen3-VL-4B-Instruct in 4 bits on the local GPU, shared by the multimodal experiments.

Runs on this machine, or on the university's Ollama server when OLLAMA_URL is set (load_model and
ollama_client.py). No image goes to an external API (LGPD). The local weights (~3 GB in 4 bits,
~8 GB downloaded) come from Hugging Face on first use, into the usual Hugging Face cache.
"""
import json
import os
import re

from PIL import Image

MODEL_ID = "Qwen/Qwen3-VL-4B-Instruct"
# Qwen3-VL answers coordinates on a 0-1000 grid relative to the image it saw, whatever its size.
# bench.py checks this on a synthetic image before any real run.
COORDINATE_SCALE = 1000
# Long side the model sees. Each 32x32 px patch is one visual token, so 1024 px is ~1000 tokens per
# tile, which fits a 6 GB GPU next to the 4-bit weights. Raise it if bench.py shows headroom.
MAX_SIDE_PX = 1024


def load_model():
    """The Ollama server when OLLAMA_URL is set (environment or .env), otherwise the local GPU."""
    from ollama_client import DEFAULT_MODEL, Ollama, load_env
    load_env()
    if os.environ.get("OLLAMA_URL"):
        model = Ollama(os.environ["OLLAMA_URL"], os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL),
                       os.environ.get("OLLAMA_API_KEY"), os.environ.get("OLLAMA_CA_BUNDLE"))
        print(f"model: {model.model_name} on the Ollama server")
        return model
    print(f"model: {MODEL_ID} on the local GPU")
    return Qwen()


def is_remote(model):
    return not isinstance(model, Qwen)


class Qwen:
    def __init__(self, model_id=MODEL_ID):
        import torch
        from transformers import AutoProcessor, BitsAndBytesConfig, Qwen3VLForConditionalGeneration
        self.torch = torch
        self.model_name = model_id
        quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                          bnb_4bit_compute_dtype=torch.bfloat16)
        self.processor = AutoProcessor.from_pretrained(model_id)
        self.model = Qwen3VLForConditionalGeneration.from_pretrained(
            model_id, quantization_config=quantization, device_map="cuda", torch_dtype=torch.bfloat16)
        self.model.eval()
        tokenizer = self.processor.tokenizer
        self.yes_ids = sorted({tokenizer.encode(w, add_special_tokens=False)[0] for w in ("yes", "Yes", " yes")})
        self.no_ids = sorted({tokenizer.encode(w, add_special_tokens=False)[0] for w in ("no", "No", " no")})

    def _inputs(self, image, prompt):
        image = fit(image)
        messages = [{"role": "user", "content": [{"type": "image", "image": image},
                                                 {"type": "text", "text": prompt}]}]
        inputs = self.processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                    return_dict=True, return_tensors="pt")
        return inputs.to(self.model.device)

    def ask(self, image, prompt, max_new_tokens=1024):
        """The model's text answer about one image (greedy, so runs are repeatable)."""
        with self.torch.inference_mode():
            inputs = self._inputs(image, prompt)
            output = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        answer = output[0, inputs["input_ids"].shape[1]:]
        return self.processor.decode(answer, skip_special_tokens=True).strip()

    def probability_yes(self, image, prompt):
        """P(yes) from the first answer token, normalised over the yes and no tokens."""
        torch = self.torch
        with torch.inference_mode():
            inputs = self._inputs(image, prompt)
            logits = self.model(**inputs).logits[0, -1].float()
        yes = torch.logsumexp(logits[self.yes_ids], dim=0)
        no = torch.logsumexp(logits[self.no_ids], dim=0)
        return torch.sigmoid(yes - no).item()

    def reset_vram(self):
        self.torch.cuda.reset_peak_memory_stats()

    def vram_peak_mb(self):
        return round(self.torch.cuda.max_memory_allocated() / 2**20)


def fit(image):
    """Shrink so the long side is at most MAX_SIDE_PX (never enlarge): bounds the visual tokens."""
    if not isinstance(image, Image.Image):
        image = Image.fromarray(image[:, :, ::-1])  # OpenCV BGR array -> PIL RGB
    scale = MAX_SIDE_PX / max(image.size)
    if scale < 1:
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    return image


def parse_points(text):
    """[(x, y), ...] on the 0-COORDINATE_SCALE grid from a grounding answer.

    The model usually answers a JSON list of {"point_2d": [x, y]}; when the JSON is cut or wrapped
    in prose, the regex still recovers every complete pair.
    """
    block = re.search(r"\[.*\]", text, re.S)
    if block:
        try:
            items = json.loads(block.group(0))
            points = [tuple(item["point_2d"]) for item in items if isinstance(item, dict) and "point_2d" in item]
            if points:
                return [(float(x), float(y)) for x, y in points]
        except (ValueError, TypeError, KeyError):
            pass
    return [(float(x), float(y)) for x, y in re.findall(r'"point_2d"\s*:\s*\[\s*([\d.]+)\s*,\s*([\d.]+)\s*\]', text)]
