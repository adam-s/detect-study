"""Live vLLM OpenAI-compatible endpoint for Qwen2.5-14B on Modal.
Reuses the huggingface-cache Volume (weights already cached by modal_qwen.py).

  uv run --with modal modal deploy modal/serve_qwen.py
  -> prints a URL like https://<you>--mech-qwen-serve-serve.modal.run
     the OpenAI base is that URL + /v1
"""
import subprocess

import modal

MODEL = "Qwen/Qwen2.5-14B-Instruct"

vllm_image = (
    modal.Image.from_registry("nvidia/cuda:12.8.1-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])  # clear the CUDA base image's entrypoint (Modal's vLLM serving pattern)
    .uv_pip_install("vllm==0.11.0", "transformers==4.57.0", "huggingface_hub[hf_transfer]")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)
hf_cache = modal.Volume.from_name("huggingface-cache", create_if_missing=True)
app = modal.App("mech-qwen-serve")


@app.function(
    image=vllm_image,
    gpu="L40S",                 # 48GB fits 14B natively; ~$1.95/hr while running
    timeout=20 * 60,
    # DEMO: keep one container always warm so there's never a 3-4 min vLLM cold
    # start mid-demo. This bills the GPU ~$1.95/hr continuously — set back to 0
    # (delete this line) after the demo to let it scale to zero again.
    min_containers=1,
    scaledown_window=120,       # extra grace after the last request (moot while min_containers=1)
    max_containers=1,
    volumes={"/root/.cache/huggingface": hf_cache},
)

@modal.concurrent(max_inputs=8)
@modal.web_server(port=8000, startup_timeout=10 * 60)
def serve():
    # tool-calling MUST be on — Pydantic AI's structured output rides on tool calls
    subprocess.Popen(
        f"vllm serve {MODEL} --host 0.0.0.0 --port 8000 --max-model-len 8192 "
        "--enable-auto-tool-choice --tool-call-parser hermes",
        shell=True,
    )