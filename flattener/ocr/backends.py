"""Local OCR inference. Import only the runtime selected for this machine."""

import platform

from flattener.models.cache import model_dir


def select_backend(requested="auto"):
    apple = platform.system() == "Darwin" and platform.machine().lower() == "arm64"
    if requested == "mlx" and not apple:
        raise ValueError("MLX requires an Apple Silicon Mac")
    if requested == "cpu":
        return "cpu"
    if apple and requested in ("auto", "mlx"):
        return "mlx"
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if requested == "cuda":
        raise ValueError("CUDA is unavailable. Check your NVIDIA driver or use --backend cpu.")
    return "cpu"


def model_key(name, backend):
    return name if backend == "mlx" else "torch_" + name


def mlx_reader(folder, prompt):
    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template

    model, processor = load(str(folder), trust_remote_code=False)
    query = apply_chat_template(processor, model.config, prompt, num_images=1)

    def read(image, limit):
        result = generate(
            model, processor, query, image=[image], max_tokens=limit,
            temperature=0, verbose=False,
        )
        return result.text, result.generation_tokens

    return read


def torch_reader(folder, prompt, device):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    options = dict(local_files_only=True, trust_remote_code=False)
    processor = AutoProcessor.from_pretrained(folder, **options)
    dtype = torch.bfloat16
    if device == "cuda" and not torch.cuda.is_bf16_supported():
        dtype = torch.float16
    model = AutoModelForImageTextToText.from_pretrained(
        folder, dtype=dtype, **options
    ).to(device).eval()
    messages = [{"role": "user", "content": [
        {"type": "image"}, {"type": "text", "text": prompt},
    ]}]
    query = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

    @torch.inference_mode()
    def read(image, limit):
        inputs = processor(text=[query], images=[image], return_tensors="pt")
        inputs = inputs.to(device=device, dtype=dtype)
        generated = model.generate(**inputs, max_new_tokens=limit, do_sample=False)
        tokens = generated[0, inputs["input_ids"].shape[1]:]
        return processor.decode(tokens, skip_special_tokens=True), len(tokens)

    return read


def reader(name, backend, prompt):
    folder = model_dir(model_key(name, backend))
    if backend == "mlx":
        return mlx_reader(folder, prompt)
    return torch_reader(folder, prompt, backend)
