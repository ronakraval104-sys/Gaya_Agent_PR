import json
import time
import urllib.request

COMFY_URL = "http://127.0.0.1:8188"

PROMPT_TEXT = (
    "Instruction: Keep the exact top-down aerial drone camera angle, exact highway intersection and lane markings, exact internal road layout, "
    "exact white plot subdivision grid lines and legible white plot numbers (1 to 85), exact central cluster of townhouse buildings, "
    "exact green landscaped kids play park strip, exact surrounding white villas/buildings, exact cars, and exact tree placements from image_1. "
    "Transform this 3D architectural aerial render into master-quality, ultra-photorealistic high-altitude drone photography "
    "shot on a Hasselblad aerial camera in warm late-afternoon golden sunlight in Udaipur, Rajasthan (near Amba Ghati, Udaipur-Salumbar Road), "
    "matching the exact color grade and golden-hour light quality of the sister aerial drone view. "
    "Upgrade the rocky hill slope along the top-left edge into deeply realistic Udaipur Aravalli terrain with authentic weathered sandstone outcrops, "
    "erosion gullies, dry-deciduous olive and sage scrub, and organic natural earth textures. "
    "Replace flat CG grass and empty ground tones with authentic varied dry-tropical grass, realistic soil transitions, crisp weathered asphalt road texture with subtle tire wear, "
    "realistic rooftop materials (parapet details, subtle shadows), rich multi-toned natural tree canopies casting grounded directional late-afternoon shadows, "
    "and realistic metallic car paint and windshield reflections. Subtle warm atmospheric depth, balanced dynamic range, zero artificial HDR halos, crisp 8k aerial photorealism."
)

workflow = {
    "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "qwen-image-2.1-turbo-Q4_K_M.gguf"}},
    "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_w4a8.safetensors", "type": "qwen_image", "device": "default"}},
    "7": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}},
    "11": {"class_type": "LoadImage", "inputs": {"image": "vistara_bird2_comp.png"}},
    "3": {
        "class_type": "TextEncodeQwenImage21",
        "inputs": {
            "prompt": PROMPT_TEXT,
            "negative_prompt": "",
            "resolution": 0,
            "clip": ["2", 0],
            "vae": ["7", 0],
            "images.image_1": ["11", 0],
        },
    },
    "4": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["3", 0]}},
    "6": {
        "class_type": "KSampler",
        "inputs": {
            "seed": 20261223,
            "steps": 14,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "simple",
            "denoise": 1.0,
            "model": ["1", 0],
            "positive": ["3", 0],
            "negative": ["4", 0],
            "latent_image": ["3", 2],
        },
    },
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["7", 0]}},
    "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "vistara/bird2_master_v1", "images": ["8", 0]}},
}

t0 = time.time()
req = urllib.request.Request(
    f"{COMFY_URL}/prompt",
    data=json.dumps({"prompt": workflow}).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req, timeout=30) as resp:
    pid = json.loads(resp.read().decode("utf-8"))["prompt_id"]
print(f"[bird2] submitted prompt_id={pid}", flush=True)

while True:
    with urllib.request.urlopen(f"{COMFY_URL}/history/{pid}", timeout=10) as r:
        hist = json.loads(r.read().decode("utf-8"))
    if pid in hist:
        entry = hist[pid]
        status = entry.get("status", {})
        print(f"[bird2] done in {time.time() - t0:.1f}s | status={status.get('status_str')}", flush=True)
        if status.get("status_str") == "error":
            print(json.dumps(status, indent=2), flush=True)
            raise RuntimeError("bird2 failed")
        for _, node_out in entry.get("outputs", {}).items():
            for im in node_out.get("images", []):
                print(f"[bird2] IMAGE: {json.dumps(im)}", flush=True)
        break
    time.sleep(3)
