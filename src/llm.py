"""Loads the local small language model and runs generation.

Model: Qwen2.5-1.5B-Instruct (1.54B params, well under the 4B cap),
served via Hugging Face `transformers` on CPU. Apache-2.0 licensed,
no API key, no network call at inference time once the weights are
cached locally under ~/.cache/huggingface.
"""
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"

_tokenizer = None
_model = None


def load_model():
    global _tokenizer, _model
    if _model is None:
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        # bfloat16 halves RAM vs float32 (~3.6GB vs ~6GB for 1.5B params) with
        # no measurable accuracy loss, which matters on a 16GB laptop.
        _model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=torch.bfloat16)
        _model.eval()
        torch.set_num_threads(8)  # use all logical cores for CPU decode
    return _tokenizer, _model


def generate(system_prompt: str, user_prompt: str, max_new_tokens: int = 90) -> str:
    tokenizer, model = load_model()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    prompt = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = tokenizer(prompt, return_tensors="pt")
    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=None,
            top_p=None,
            top_k=None,
            pad_token_id=tokenizer.eos_token_id,
        )
    new_tokens = output[0][inputs["input_ids"].shape[1]:]
    return tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
