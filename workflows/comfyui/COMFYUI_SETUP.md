# ComfyUI Local Setup Guide (Gaya Standard)

This guide covers setting up local **ComfyUI** image and video generation alongside **Gaya**, **Mini Gaya**, and the **Council of Gaya** dashboard.

---

## 1. Mandatory Gaya Setup / Update Check (VRAM Rule)

Whenever **setting up or updating Gaya**, always detect the machine's GPU VRAM first (`nvidia-smi --query-gpu=name,memory.total --format=csv,noheader`) and prompt the user:

| GPU VRAM | What Gaya Offers |
| --- | --- |
| **> 8 GB VRAM** | Ask: *"Your GPU has more than 8 GB VRAM. Would you like to enable **local Image + Video generation** in ComfyUI?"* |
| **4 GB – 8 GB VRAM** | Ask / default to **Image Generation only**. Full HD (`1080p`) image generation runs reliably on **4 GB VRAM** with `--lowvram --disable-pinned-memory` and fast distilled/quantized workflows (e.g., `MOSS_IMAGE_8STEP_TURBO.json`). |
| **< 4 GB / CPU-only** | Skip local ComfyUI setup; use cloud/MCP image tools instead. |

---

## 2. Install ComfyUI (Windows Portable)

1. Download **ComfyUI Windows Portable** (NVIDIA CUDA build) from the official ComfyUI releases page.
2. Extract it to:
   ```text
   D:\Ai_Tools\ComfyUI_windows_portable
   ```
3. Launch ComfyUI with low-VRAM-safe flags:
   ```powershell
   Set-Location -LiteralPath 'D:\Ai_Tools\ComfyUI_windows_portable'
   & '.\python_embeded\python.exe' -s 'ComfyUI\main.py' `
     --windows-standalone-build `
     --lowvram `
     --disable-pinned-memory `
     --port 8188
   ```
4. Verify the UI and API are live:
   - Web UI: `http://127.0.0.1:8188`
   - System stats: `http://127.0.0.1:8188/system_stats`

---

## 3. Folder Structure & Models

Place downloaded weights in the standard ComfyUI directories under `D:\Ai_Tools\ComfyUI_windows_portable\ComfyUI\models\`:

- `checkpoints\` — SDXL / Flux / base checkpoints
- `diffusion_models\` — UNET / DiT models (e.g., Ideogram/MOSS/Wan/MiniMax-compatible weights)
- `text_encoders\` — CLIP / T5 / Qwen text encoders
- `vae\` — Matching VAE files
- `loras\` — Style & character LoRAs
- `controlnet\` — ControlNet weights (depth, canny, pose)

> **Tip (4–8 GB VRAM):** Always enable `--lowvram --disable-pinned-memory`, use FP8/GGUF/quantized weights when available, and keep batch size at `1` for Full HD (`1920×1080` or `1080×1920`) generation.

---

## 4. Import Workflows Into ComfyUI

Copy the `.json` workflows from this repository into:
```text
D:\Ai_Tools\ComfyUI_windows_portable\ComfyUI\user\default\workflows\
```
Or drag-and-drop any `.json` file directly onto the ComfyUI browser canvas.

### Included Workflows

1. **`base/` — Core Production Workflows**
   - `IDEOGRAM_ULTRA_WORKFLOW-V2.json` — High-detail image workflow
   - `MOSS_IMAGE_8STEP_TURBO.json` — Fast 8-step turbo image workflow (great for 4–8 GB VRAM Full HD)
   - `dr_aiman_ref2va_live.json` — Reference-to-Video + Audio workflow (recommended for **> 8 GB VRAM**)
   - `ideogram_workflow.json` — Base Ideogram workflow template

2. **`rajatji_taxcorp/` — Rajat ji Tax Corp API Batch Runners**
   - `run_comfy_batch_v2.py` — Automated batch fixture material renders
   - `run_comfy_ideogram4.py` — Image-to-image / edit pipeline runner
   - `run_comfy_ideogram4_t2i.py` — Text-to-image prop/scene runner
   - `run_comfy_minimax_h3.py` — High-fidelity lifestyle & card render runner

3. **`vistara/` — Vistara ArchViz MiniMax H3 4K Workflows & Runners**
   - `archviz_minimax_h3_tier1_2k_to_4k.json` — Tier 1 workflow (2K → 4K enhancement)
   - `archviz_minimax_h3_tier2_native_4k_hero.json` — Tier 2 workflow (native 4K hero image generation using MiniMax H3)
   - `run_vistara_bird2.py`, `run_vistara_kids_view1.py`, `run_vistara_remaining3.py` — API runner scripts for Vistara scenes

4. **`character_photoshoots/` — Consistent Character Workflow JSONs**
   - 8 ready-to-run photoshoot workflows (`ananya_*`, `rajmata_*`, `shekhar_*`, `veerendra_*`)

---

## 5. Install Missing Custom Nodes

1. Open ComfyUI → **Manager** → **Install Missing Custom Nodes**.
2. Restart ComfyUI after installing.
3. Re-run any failed node check inside `ComfyUI` console logs.

---

## 6. Connect to Gaya & Council Dashboard

- Council of Gaya checks `http://127.0.0.1:8188/system_stats` automatically via `council_of_gaya/lib/connectors/comfyui.ts`.
- To trigger a Python runner script against the live server:
  ```powershell
  python workflows\comfyui\rajatji_taxcorp\run_comfy_batch_v2.py
  ```
- If you hit **CUDA out of memory**, drop resolution one step, ensure `--lowvram` is set, and close GPU-heavy processes (or unload local LLM/audio models first).
