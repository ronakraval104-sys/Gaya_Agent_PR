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


def wait_for_comfy(timeout_s=90):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            stats = get_json("/system_stats")
            print("ComfyUI UP! Device:", stats.get("devices", [{}])[0].get("name", "unknown"))
            return True
        except Exception:
            time.sleep(2)
    return False


def build_ideogram4_prompt():
    # Official Ideogram 4 JSON format with exact bounding boxes for props & table
    return json.dumps({
        "high_level_description": (
            "A minimalist Scandinavian retail catalogue studio photograph of a seamless welded "
            "brushed stainless steel High Table (25x25mm square tube frame) with a single "
            "continuous flush edge-to-edge light grey concrete magnetic tabletop, styled with "
            "curated fashion props neatly positioned on top against a clean flat warm off-white wall."
        ),
        "style_description": {
            "aesthetics": "minimal, clean, Scandinavian editorial, architectural commercial, quiet luxury",
            "lighting": "soft diffused studio daylight from the upper left, gentle realistic contact shadows on the tabletop and floor, subtle satin reflections on brushed stainless steel, no harsh highlights",
            "photo": "50mm lens, sharp focus edge to edge, natural commercial product photography, balanced neutral exposure, clean eye-slightly-above 3/4 view",
            "medium": "photograph",
            "color_palette": ["#EFECE8", "#D8D6D2", "#9DA0A3", "#8A8D91", "#1B1C1E", "#D6CBB8"]
        },
        "compositional_deconstruction": {
            "background": "Completely clean, uninterrupted smooth flat warm off-white studio wall meeting a smooth light warm-grey concrete floor with subtle baseboard trim. No windows, no beams, no alcoves, no clutter.",
            "elements": [
                {
                    "type": "obj",
                    "bbox": [0.22, 0.08, 0.78, 0.90],
                    "desc": "Seamless welded and ground 25x25mm brushed stainless steel rectangular High Table (sled leg end frames, zero corner brackets) with ONE single continuous edge-to-edge light grey concrete tabletop slab flush inside the frame (zero dividing seams)."
                },
                {
                    "type": "obj",
                    "bbox": [0.18, 0.25, 0.34, 0.39],
                    "desc": "Minimalist structured matte black leather tote bag standing upright on the rear-left of the concrete tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.28, 0.20, 0.36, 0.33],
                    "desc": "Pair of clean low-top neutral cream leather sneakers placed neatly beside each other on the front-left of the tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.29, 0.42, 0.37, 0.57],
                    "desc": "Neatly folded cream ribbed knitwear sweater resting flat in the center of the concrete tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.34, 0.54, 0.39, 0.62],
                    "desc": "Sleek dark-tinted tortoiseshell fashion sunglasses resting beside the folded sweater on the tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.35, 0.64, 0.43, 0.80],
                    "desc": "Small matte-black rectangular metal magnetic display tray holding a clean text-free minimalist magazine on the right side of the tabletop."
                }
            ]
        }
    })


def main():
    if not wait_for_comfy(240):
        print("ERROR: ComfyUI did not start within 240s.")
        return

    info = get_json("/object_info")
    # Inspect exact required input names for key nodes
    for node_cls in ["ModelSamplingAuraFlow", "CFGOverride", "DualModelGuider", "SamplerCustomAdvanced", "BasicScheduler", "RandomNoise"]:
        req = info.get(node_cls, {}).get("input", {}).get("required", {})
        print(node_cls, "required:", list(req.keys()))

    # Build API workflow matching IDEOGRAM_ULTRA_WORKFLOW-V2 img2img core
    prompt_text = build_ideogram4_prompt()
    seed = random.randint(1, 2**31 - 1)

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
            "class_type": "LoadImage",
            "inputs": {"image": "TBL01_base_3q.png"},
        },
        "6": {
            "class_type": "ImageScale",
            "inputs": {
                "image": ["5", 0],
                "upscale_method": "lanczos",
                "width": 1024,
                "height": 1024,
                "crop": "center",
            },
        },
        "7": {
            "class_type": "VAEEncode",
            "inputs": {"pixels": ["6", 0], "vae": ["4", 0]},
        },
        "8": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": prompt_text, "clip": ["3", 0]},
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
            "inputs": {"model": ["11", 0], "scheduler": "simple", "steps": 24, "denoise": 0.62},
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
                "latent_image": ["7", 0],
            },
        },
        "17": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["16", 0], "vae": ["4", 0]},
        },
        "18": {
            "class_type": "SaveImage",
            "inputs": {"images": ["17", 0], "filename_prefix": "TBL01_IDEOGRAM4"},
        },
    }

    # Check if DualModelGuider uses different arg names and print before submitting
    dmg_req = info.get("DualModelGuider", {}).get("input", {}).get("required", {})
    cfg_req = info.get("CFGOverride", {}).get("input", {}).get("required", {})
    if "model_cond" in dmg_req:
        graph["12"]["inputs"] = {
            "model_cond": ["11", 0],
            "model_uncond": ["2", 0],
            "positive": ["8", 0],
            "negative": ["9", 0],
            "cfg": 5.0,
        }
    if "override_cfg" in cfg_req:
        graph["11"]["inputs"] = {"model": ["10", 0], "override_cfg": 3.0, "start_percent": 0.7, "end_percent": 1.0}
    if "sampling" in info.get("ModelSamplingAuraFlow", {}).get("input", {}).get("required", {}):
        graph["10"]["inputs"]["sampling"] = "flow"

    # Match exact required keys dynamically for DualModelGuider/CFGOverride just in case
    print("DualModelGuider keys:", list(dmg_req.keys()))
    print("CFGOverride keys:", list(cfg_req.keys()))

    res = post_json("/prompt", {"prompt": graph})
    pid = res.get("prompt_id")
    print("Submitted prompt_id:", pid)
    if not pid:
        print("Submission response:", res)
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
                dst = os.path.join(OUT_DIR, "TBL01_COMFY_ideogram4_test.png")
                shutil.copy2(src, dst)
                print("SAVED_OUTPUT:", dst)
            else:
                print("No images in outputs:", hist[pid].get("outputs", {}))
                print("Status messages:", status.get("messages", []))
            return
        time.sleep(3)
    print("TIMEOUT waiting for ComfyUI render.")


if __name__ == "__main__":
    main()
