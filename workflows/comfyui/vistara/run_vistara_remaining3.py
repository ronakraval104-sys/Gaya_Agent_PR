import json
import time
import urllib.request
import urllib.error

COMFY_URL = "http://127.0.0.1:8188"

JOBS = [
    {
        "name": "kids_view2",
        "image": "vistara_kids_view2_comp.png",
        "prefix": "vistara/kids_view2_master_v1",
        "seed": 20261221,
        "prompt": (
            "Instruction: Keep the exact composition, camera angle, foreground gazebo pergola with wicker lounge sofa on wooden deck, "
            "curved wooden park benches, brick walkway, pink and white flowering hedges, distant kids playground equipment (yellow slides and red-yellow swings), "
            "parked black sedan and distant white cars, wide road with white plot grid lines, row of classical arched townhouses/villas, palm trees, canopy trees, "
            "overhanging top branch, and exact wispy sky cloud pattern from image_1. "
            "Transform this 3D architectural render into master-quality, ultra-photorealistic architectural photography shot on a full-frame camera "
            "with a 24mm tilt-shift lens in late-afternoon golden sunlight in Udaipur, Rajasthan (near Amba Ghati, Udaipur-Salumbar Road), "
            "matching the warm golden mood and natural dynamic range of a sister view from the same park. "
            "Upgrade the background hillside behind the villas and trees into authentic, deeply realistic layered Aravalli hills with rugged rocky sandstone outcrops, "
            "dry-deciduous olive-green and sage scrub vegetation, and subtle distant misty warm ridges extending gracefully behind the right treeline. "
            "Replace the flat CG grass with lush, hyper-detailed manicured natural lawn grass with visible blade variation and soft shadows. "
            "Give the gazebo tinted glass/polycarbonate roof realistic sky reflections, natural teak grain on the deck and benches, "
            "rich translucent foliage on the palms and flowering frangipani/bougainvillea trees, authentic asphalt road texture, and crisp car clear-coat reflections. "
            "Cohesive warm golden late-afternoon natural sunlight matching the soft wispy golden clouds in the sky, crisp 8k photorealism."
        ),
    },
    {
        "name": "bird1",
        "image": "vistara_bird1_comp.png",
        "prefix": "vistara/bird1_master_v1",
        "seed": 20261222,
        "prompt": (
            "Instruction: Keep the exact top-down aerial drone camera angle, exact highway intersection and lane markings, exact internal road layout, "
            "exact white plot subdivision grid lines and legible white plot numbers (1 to 85), exact central cluster of townhouse buildings, "
            "exact green landscaped kids play park strip, exact surrounding white villas/buildings, exact cars, and exact tree placements from image_1. "
            "Transform this 3D architectural aerial render into master-quality, ultra-photorealistic high-altitude drone photography "
            "shot on a Hasselblad aerial camera in warm late-afternoon golden sunlight in Udaipur, Rajasthan (near Amba Ghati, Udaipur-Salumbar Road). "
            "Upgrade the rocky hill slope along the top-right edge into deeply realistic Udaipur Aravalli terrain with authentic weathered sandstone outcrops, "
            "erosion gullies, dry-deciduous olive and sage scrub, and organic natural earth textures. "
            "Replace flat CG grass and empty ground tones with authentic varied dry-tropical grass, realistic soil transitions, crisp weathered asphalt road texture with subtle tire wear, "
            "realistic rooftop materials (parapet details, solar/water-tank shadows, subtle dust), rich multi-toned natural tree canopies casting grounded directional late-afternoon shadows, "
            "and realistic metallic car paint and windshield reflections. Subtle warm atmospheric depth, balanced dynamic range, zero artificial HDR halos, crisp 8k aerial photorealism."
        ),
    },
    {
        "name": "bird2",
        "image": "vistara_bird2_comp.png",
        "prefix": "vistara/bird2_master_v1",
        "seed": 20261223,
        "prompt": (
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
        ),
    },
]

def build_workflow(job):
    return {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "qwen-image-2.1-turbo-Q4_K_M.gguf"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_w4a8.safetensors", "type": "qwen_image", "device": "default"}},
        "7": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}},
        "11": {"class_type": "LoadImage", "inputs": {"image": job["image"]}},
        "3": {
            "class_type": "TextEncodeQwenImage21",
            "inputs": {
                "prompt": job["prompt"],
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
                "seed": job["seed"],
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
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": job["prefix"], "images": ["8", 0]}},
    }

def run_job(job):
    t0 = time.time()
    req_body = json.dumps({"prompt": build_workflow(job)}).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=req_body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    pid = result["prompt_id"]
    print(f"[{job['name']}] submitted prompt_id={pid}", flush=True)
    while True:
        with urllib.request.urlopen(f"{COMFY_URL}/history/{pid}", timeout=10) as r:
            hist = json.loads(r.read().decode("utf-8"))
        if pid in hist:
            entry = hist[pid]
            status = entry.get("status", {})
            elapsed = time.time() - t0
            print(f"[{job['name']}] done in {elapsed:.1f}s | status={status.get('status_str')}", flush=True)
            if status.get("status_str") == "error":
                print(json.dumps(status, indent=2), flush=True)
                raise RuntimeError(f"{job['name']} failed")
            for _, node_out in entry.get("outputs", {}).items():
                for im in node_out.get("images", []):
                    print(f"[{job['name']}] IMAGE: {json.dumps(im)}", flush=True)
            break
        time.sleep(3)

for j in JOBS:
    run_job(j)
print("ALL_DONE", flush=True)
