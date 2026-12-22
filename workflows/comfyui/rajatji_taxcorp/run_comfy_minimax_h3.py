import json
import os
import random
import shutil
import time
import urllib.request

COMFY = "http://127.0.0.1:8188"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders")
COMFY_OUT = r"D:\Ai_Tools\ComfyUI_windows_portable\ComfyUI\output"
os.makedirs(OUT_DIR, exist_ok=True)


def get_json(path):
    with urllib.request.urlopen(f"{COMFY}{path}", timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def post_json(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def run_h3_edit(tag, prompt, width, height, out_name, steps=8):
    seed = random.randint(1, 2**31 - 1)
    print(f"=== [MiniMax H3: {tag}] {width}x{height}, {steps} steps, seed={seed} ===")

    graph = {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {
                "unet_name": "minimax_h3_image_pruned_w4a8.safetensors",
                "weight_dtype": "default",
            },
        },
        "2": {
            "class_type": "MiniMaxH3TurboLoRA",
            "inputs": {
                "model": ["1", 0],
                "lora_name": "minimax_h3_turbo_v4_step600_ema.safetensors",
                "strength": 1.0,
                "low_vram": True,
            },
        },
        "3": {
            "class_type": "MiniMaxH3SigmaShift",
            "inputs": {
                "model": ["2", 0],
                "shift_video": 12.0,
                "shift_audio": 3.0,
            },
        },
        "4": {
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "qwen3vl_32b_minimax_h3_int4_convrot.safetensors",
                "type": "minimax",
                "device": "default",
            },
        },
        "5": {
            "class_type": "VAELoader",
            "inputs": {
                "vae_name": "minimax_h3_image_vae_fp16.safetensors",
            },
        },
        "6": {
            "class_type": "LoadImage",
            "inputs": {
                "image": "TBL01_base_3q.png",
            },
        },
        "7": {
            "class_type": "MiniMaxH3ImageConditioning",
            "inputs": {
                "clip": ["4", 0],
                "vae": ["5", 0],
                "prompt": prompt,
                "width": width,
                "height": height,
                "images.image_1": ["6", 0],
            },
        },
        "8": {
            "class_type": "EmptyMiniMaxH3ImageLatentAV",
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1,
            },
        },
        "9": {
            "class_type": "BasicGuider",
            "inputs": {
                "model": ["3", 0],
                "conditioning": ["7", 0],
            },
        },
        "10": {
            "class_type": "MiniMaxH3TurboSampler",
            "inputs": {},
        },
        "11": {
            "class_type": "BasicScheduler",
            "inputs": {
                "model": ["3", 0],
                "scheduler": "simple",
                "steps": steps,
                "denoise": 1.0,
            },
        },
        "12": {
            "class_type": "RandomNoise",
            "inputs": {"noise_seed": seed},
        },
        "13": {
            "class_type": "SamplerCustomAdvanced",
            "inputs": {
                "noise": ["12", 0],
                "guider": ["9", 0],
                "sampler": ["10", 0],
                "sigmas": ["11", 0],
                "latent_image": ["7", 1],
            },
        },
        "14": {
            "class_type": "VAEDecode",
            "inputs": {
                "samples": ["13", 0],
                "vae": ["5", 0],
            },
        },
        "15": {
            "class_type": "SaveImage",
            "inputs": {
                "images": ["14", 0],
                "filename_prefix": f"TBL01_H3_{tag}",
            },
        },
    }

    res = post_json("/prompt", {"prompt": graph})
    pid = res.get("prompt_id")
    if not pid:
        print("  ERROR submitting:", res)
        return
    print("  Submitted prompt_id:", pid)

    t0 = time.time()
    while time.time() - t0 < 900:
        hist = get_json(f"/history/{pid}")
        if pid in hist:
            status = hist[pid].get("status", {})
            imgs = hist[pid].get("outputs", {}).get("15", {}).get("images", [])
            print(f"  [{tag}] finished in {time.time()-t0:.1f}s | status={status.get('status_str')}")
            if imgs:
                f = imgs[0]
                src = os.path.join(COMFY_OUT, f.get("subfolder", ""), f["filename"])
                dst = os.path.join(OUT_DIR, out_name)
                shutil.copy2(src, dst)
                print("  SAVED:", dst)
            else:
                print("  MESSAGES:", status.get("messages", []))
            return
        time.sleep(3)
    print(f"  [{tag}] TIMEOUT")


def main():
    # Wait briefly in case ComfyUI is finishing load
    for _ in range(15):
        try:
            get_json("/system_stats")
            break
        except Exception:
            time.sleep(2)

    run_h3_edit(
        "LIFESTYLE",
        (
            "Transform <Picture 1> into a photorealistic minimalist Scandinavian retail catalogue editorial photograph. "
            "Keep the EXACT table geometry, proportions, and 3/4 camera angle from <Picture 1>: two rectangular sled-leg end frames "
            "with completely open empty floor space between them (NO bottom center stretcher bar, NO lower horizontal rail, NO corner brackets). "
            "Render the 25x25mm square tube frame in seamless welded brushed stainless steel, and the tabletop as ONE single continuous flush "
            "edge-to-edge light-grey architectural concrete slab inlaid cleanly inside the steel rim (zero seams, zero overhang). "
            "Place the table against a completely clean, uninterrupted smooth flat warm off-white plaster studio wall with a simple baseboard "
            "and smooth light concrete floor (NO windows, NO beams, NO alcoves). Keep generous headroom above the props and floor margin below the legs. "
            "Style neatly on top of the concrete tabletop: a structured matte-black leather tote bag with twin handles on the rear-left, "
            "a pair of cream leather low-top sneakers on the front-left, a neatly folded thick cream ribbed knitwear sweater in the center, "
            "dark tortoiseshell fashion sunglasses beside the sweater, and a shallow matte-black rectangular metal display tray holding a closed text-free "
            "minimalist magazine on the right. Soft diffused natural daylight from the upper left with realistic contact shadows."
        ),
        1280,
        896,
        "TBL01_H3_lifestyle_concrete.png",
        steps=8,
    )

    run_h3_edit(
        "CARD_OAK",
        (
            "Transform <Picture 1> into a photorealistic minimalist Scandinavian retail catalogue studio product card photograph "
            "on a pure seamless soft light-grey #F2F2F2 studio background with a gentle natural directional shadow on the floor. "
            "Keep the EXACT table geometry, proportions, and 3/4 camera angle from <Picture 1>: two rectangular sled-leg end frames "
            "with completely open empty space between them (NO bottom center bar, NO corner brackets). "
            "Render the seamless welded 25x25mm square tube frame in realistic satin brushed stainless steel, and the tabletop as "
            "ONE single continuous flush edge-to-edge warm natural oak wood veneer panel inlaid inside the steel rim with fine continuous wood grain "
            "and ZERO dividing seams. No props, no clutter, no text."
        ),
        1024,
        1024,
        "TBL01_H3_card_oak_veneer.png",
        steps=8,
    )


if __name__ == "__main__":
    main()
