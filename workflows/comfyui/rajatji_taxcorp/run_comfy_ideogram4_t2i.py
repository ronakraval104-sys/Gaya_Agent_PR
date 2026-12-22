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
    with urllib.request.urlopen(f"{COMFY}{path}", timeout=10) as r:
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


def build_prompt():
    # Official Ideogram 4 JSON format (yx normalized bbox: [y1, x1, y2, x2])
    return json.dumps({
        "high_level_description": (
            "A minimalist Scandinavian retail catalogue editorial studio photograph of a single "
            "seamless welded brushed stainless steel rectangular High Table with a single continuous "
            "flush edge-to-edge light grey concrete tabletop, styled with a black leather tote bag, "
            "cream leather sneakers, a folded cream knitwear sweater, dark sunglasses, and a small "
            "matte-black display tray holding a magazine, placed against a completely clean flat warm "
            "off-white studio wall and light concrete floor."
        ),
        "style_description": {
            "aesthetics": "minimal, clean, Scandinavian editorial, architectural commercial, quiet luxury",
            "lighting": "soft diffused natural studio daylight from the left casting gentle realistic contact shadows under the table legs and every prop on the tabletop, subtle satin reflections on brushed stainless steel",
            "photo": "50mm lens, sharp focus across the table and props, natural commercial product photography, balanced neutral exposure, three-quarter angle slightly above tabletop level",
            "medium": "photograph",
            "color_palette": ["#EFECE8", "#DCD8D3", "#B9B8B4", "#8F9296", "#1C1D1F", "#E3DACB"]
        },
        "compositional_deconstruction": {
            "background": (
                "Completely clean, uninterrupted smooth flat warm off-white plaster studio wall with "
                "a subtle simple white baseboard meeting a smooth light warm-grey poured concrete floor. "
                "No windows, no beams, no alcoves, no furniture, no extra tables, no clutter."
            ),
            "elements": [
                {
                    "type": "obj",
                    "bbox": [0.33, 0.11, 0.94, 0.89],
                    "desc": (
                        "Single standalone rectangular retail display High Table (1800W x 800D x 850H mm proportions). "
                        "Frame made of seamless welded and ground 25x25mm brushed stainless steel square tube with "
                        "sled-leg end frames and zero visible corner brackets or screws. Top is ONE single continuous "
                        "edge-to-edge smooth light grey concrete slab seated completely flush inside the steel frame "
                        "(zero dividing seams). Open empty concrete floor space underneath the table with no lower table."
                    )
                },
                {
                    "type": "obj",
                    "bbox": [0.15, 0.29, 0.36, 0.43],
                    "desc": "Structured minimalist matte black grained leather tote bag with twin top handles standing upright on the rear-left of the concrete tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.29, 0.22, 0.38, 0.34],
                    "desc": "Pair of clean minimalist low-top cream leather sneakers placed neatly side-by-side in front of the black tote bag on the left side of the tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.31, 0.39, 0.40, 0.54],
                    "desc": "Neatly folded thick cream ribbed knitwear sweater resting flat in the center of the concrete tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.36, 0.52, 0.41, 0.61],
                    "desc": "Sleek dark tortoiseshell acetate fashion sunglasses with dark tinted lenses resting neatly on the tabletop beside the folded sweater."
                },
                {
                    "type": "obj",
                    "bbox": [0.35, 0.60, 0.43, 0.78],
                    "desc": "Small shallow matte-black rectangular metal magnetic display tray holding a clean closed minimalist hardcover magazine with no readable text, placed on the right side of the tabletop."
                }
            ]
        }
    })


def main():
    seed = random.randint(1, 2**31 - 1)
    print("Submitting Ideogram 4 txt2img (1152x896, 28 steps, seed:", seed, ")")

    graph = {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": "ideogram4_fp8_scaled.safetensors", "weight_dtype": "default"},
        },
        "2": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": "ideogram4_unconditional_fp8_scaled.safetensors", "weight_dtype": "default"},
        },
        "3": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": "qwen3vl_8b_fp8_scaled.safetensors", "type": "ideogram4", "device": "default"},
        },
        "4": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "flux2-vae.safetensors"},
        },
        "5": {
            "class_type": "EmptyFlux2LatentImage",
            "inputs": {"width": 1152, "height": 896, "batch_size": 1},
        },
        "8": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": build_prompt(), "clip": ["3", 0]},
        },
        "9": {
            "class_type": "ConditioningZeroOut",
            "inputs": {"conditioning": ["8", 0]},
        },
        "10": {
            "class_type": "ModelSamplingAuraFlow",
            "inputs": {"model": ["1", 0], "shift": 5.0},
        },
        "11": {
            "class_type": "CFGOverride",
            "inputs": {"model": ["10", 0], "cfg": 3.0, "start_percent": 0.7, "end_percent": 1.0},
        },
        "12": {
            "class_type": "DualModelGuider",
            "inputs": {
                "model": ["11", 0],
                "model_negative": ["2", 0],
                "positive": ["8", 0],
                "negative": ["9", 0],
                "cfg": 5.0,
            },
        },
        "13": {
            "class_type": "KSamplerSelect",
            "inputs": {"sampler_name": "euler"},
        },
        "14": {
            "class_type": "BasicScheduler",
            "inputs": {"model": ["11", 0], "scheduler": "simple", "steps": 28, "denoise": 1.0},
        },
        "15": {
            "class_type": "RandomNoise",
            "inputs": {"noise_seed": seed},
        },
        "16": {
            "class_type": "SamplerCustomAdvanced",
            "inputs": {
                "noise": ["15", 0],
                "guider": ["12", 0],
                "sampler": ["13", 0],
                "sigmas": ["14", 0],
                "latent_image": ["5", 0],
            },
        },
        "17": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["16", 0], "vae": ["4", 0]},
        },
        "18": {
            "class_type": "SaveImage",
            "inputs": {"images": ["17", 0], "filename_prefix": "TBL01_IDEOGRAM4_T2I"},
        },
    }

    res = post_json("/prompt", {"prompt": graph})
    pid = res.get("prompt_id")
    print("Submitted prompt_id:", pid)
    if not pid:
        print("ERROR:", res)
        return

    t0 = time.time()
    while time.time() - t0 < 600:
        hist = get_json(f"/history/{pid}")
        if pid in hist:
            status = hist[pid].get("status", {})
            print("Finished in", round(time.time() - t0, 1), "s | status:", status.get("status_str"))
            outputs = hist[pid].get("outputs", {}).get("18", {}).get("images", [])
            if outputs:
                fname = outputs[0]["filename"]
                sub = outputs[0].get("subfolder", "")
                src = os.path.join(COMFY_OUT, sub, fname) if sub else os.path.join(COMFY_OUT, fname)
                dst = os.path.join(OUT_DIR, "TBL01_COMFY_ideogram4_t2i_props.png")
                shutil.copy2(src, dst)
                print("SAVED_OUTPUT:", dst)
            else:
                print("No images:", status.get("messages", []))
            return
        time.sleep(3)
    print("TIMEOUT")


if __name__ == "__main__":
    main()
