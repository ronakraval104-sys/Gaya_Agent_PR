import json
import os
import time
import urllib.request
import urllib.error

COMFY_URL = "http://127.0.0.1:8188"
IMAGE_NAME = "vistara_kids_view1_comp.png"
OUTPUT_PREFIX = "vistara/kids_view1_master_v1"

PROMPT_TEXT = (
    "Instruction: Keep the exact composition, camera angle, playground equipment geometry and positions "
    "(red and yellow swing set, two yellow slides, blue circular merry-go-round, two yellow-red spring riders, "
    "red-yellow climbing frame and rope net), wooden benches, white and dark parked cars, wide road with white plot grid lines, "
    "row of classical arched townhouses/villas, palm trees, flowering pink hedges, brick walkway, and exact sky cloud pattern from image_1. "
    "Transform this 3D architectural render into master-quality, ultra-photorealistic architectural photography shot on a full-frame camera "
    "with a 24mm tilt-shift lens in late-afternoon golden sunlight in Udaipur, Rajasthan (near Amba Ghati, Udaipur-Salumbar Road). "
    "Upgrade the background mountain range behind the villas into authentic, deeply realistic layered Aravalli hills with rugged rocky sandstone outcrops, "
    "dry-deciduous olive-green and sage scrub vegetation, and subtle distant misty blue-warm ridges extending gracefully along the far-left horizon behind the trees. "
    "Replace the flat CG grass with lush, hyper-detailed manicured natural lawn grass with visible blade variation and soft shadows. "
    "Upgrade the reddish-brown, blue, and teal playground mat to authentic textured poured-in-place granular EPDM rubber with subtle matte reflections and crisp grounding contact shadows under every pole and spring. "
    "Give the playground metal realistic painted powder-coated steel sheen and subtle sunlit rim highlights. "
    "Enhance the bougainvillea-style pink and white flowering hedges, traveller's palm, date palms, and canopy trees with rich natural foliage translucency and realistic leaf detail. "
    "Refine the townhouse plaster facades, dark arched window glass reflections, asphalt road texture, interlocking brick pavers, and car clear-coat reflections. "
    "Maintain cohesive warm golden late-afternoon natural sunlight from the upper right matching the soft wispy golden clouds in the sky, "
    "with natural atmospheric depth, balanced dynamic range, zero artificial HDR halos, crisp 8k photorealism."
)

# API-format workflow matching verve_i2i_01_hero_aerial.json (Qwen Image 2.1 Turbo Q4_K_M)
workflow = {
    "1": {
        "class_type": "UnetLoaderGGUF",
        "inputs": {
            "unet_name": "qwen-image-2.1-turbo-Q4_K_M.gguf"
        }
    },
    "2": {
        "class_type": "CLIPLoader",
        "inputs": {
            "clip_name": "qwen3vl_8b_w4a8.safetensors",
            "type": "qwen_image",
            "device": "default"
        }
    },
    "7": {
        "class_type": "VAELoader",
        "inputs": {
            "vae_name": "qwen_image_2.1_vae_bf16.safetensors"
        }
    },
    "11": {
        "class_type": "LoadImage",
        "inputs": {
            "image": IMAGE_NAME
        }
    },
    "3": {
        "class_type": "TextEncodeQwenImage21",
        "inputs": {
            "prompt": PROMPT_TEXT,
            "negative_prompt": "",
            "resolution": 0,
            "clip": ["2", 0],
            "vae": ["7", 0],
            "images.image_1": ["11", 0]
        }
    },
    "4": {
        "class_type": "ConditioningZeroOut",
        "inputs": {
            "conditioning": ["3", 0]
        }
    },
    "6": {
        "class_type": "KSampler",
        "inputs": {
            "seed": 20261220,
            "steps": 14,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "simple",
            "denoise": 1.0,
            "model": ["1", 0],
            "positive": ["3", 0],
            "negative": ["4", 0],
            "latent_image": ["3", 2]
        }
    },
    "8": {
        "class_type": "VAEDecode",
        "inputs": {
            "samples": ["6", 0],
            "vae": ["7", 0]
        }
    },
    "9": {
        "class_type": "SaveImage",
        "inputs": {
            "filename_prefix": OUTPUT_PREFIX,
            "images": ["8", 0]
        }
    }
}

def wait_for_server(timeout=180):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY_URL}/system_stats", timeout=3) as r:
                if r.status == 200:
                    print(f"ComfyUI online after {time.time() - t0:.1f}s")
                    return True
        except Exception:
            pass
        time.sleep(2)
    return False

if not wait_for_server():
    raise RuntimeError("ComfyUI did not come online in time")

req_body = json.dumps({"prompt": workflow}).encode("utf-8")
req = urllib.request.Request(
    f"{COMFY_URL}/prompt",
    data=req_body,
    headers={"Content-Type": "application/json"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print("HTTP ERROR:", e.code, e.read().decode("utf-8", errors="ignore"))
    raise

prompt_id = result["prompt_id"]
print(f"Submitted prompt_id: {prompt_id}")
t_start = time.time()

while True:
    with urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}", timeout=10) as r:
        hist = json.loads(r.read().decode("utf-8"))
    if prompt_id in hist:
        entry = hist[prompt_id]
        status = entry.get("status", {})
        print(f"Completed in {time.time() - t_start:.1f}s | status={status.get('status_str')}")
        if status.get("status_str") == "error":
            print(json.dumps(status, indent=2))
            raise RuntimeError("ComfyUI execution failed")
        outputs = entry.get("outputs", {})
        for node_id, node_out in outputs.items():
            for im in node_out.get("images", []):
                print("IMAGE:", json.dumps(im))
        break
    time.sleep(3)
