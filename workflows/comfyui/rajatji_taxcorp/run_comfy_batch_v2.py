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


def make_prompt(frame_desc, top_desc, top_hex):
    return json.dumps({
        "high_level_description": (
            f"A wide-framed minimalist Scandinavian retail catalogue studio photograph of a single "
            f"rectangular display High Table ({frame_desc} with {top_desc}), pulled back with generous "
            f"empty wall space above and open floor space below so all table legs and every prop on top "
            f"are completely visible inside the frame, styled against a clean flat warm off-white wall."
        ),
        "style_description": {
            "aesthetics": "minimal, clean, Scandinavian editorial, architectural commercial, quiet luxury, wide studio framing",
            "lighting": "soft diffused natural studio daylight from the upper left casting gentle realistic shadows across the tabletop, smooth wall, and concrete floor",
            "photo": "35mm wide-normal lens pulled back for generous breathing room around the whole table and props, sharp edge-to-edge focus, three-quarter camera angle slightly above tabletop height",
            "medium": "photograph",
            "color_palette": ["#EFECE8", "#DCD8D3", top_hex, "#8C9095", "#1C1D1F", "#E3DACB"]
        },
        "compositional_deconstruction": {
            "background": (
                "Completely clean, uninterrupted smooth flat warm off-white plaster studio wall with "
                "a subtle simple white baseboard meeting a smooth light warm-grey poured concrete floor. "
                "Generous empty wall space occupying the top quarter of the image. No windows, no beams, "
                "no alcoves, no extra tables, no clutter."
            ),
            "elements": [
                {
                    "type": "obj",
                    "bbox": [0.40, 0.14, 0.90, 0.86],
                    "desc": (
                        f"Single standalone rectangular retail High Table (1800W x 800D x 850H mm proportions), "
                        f"fully visible from top edge to bottom feet with margin below. Frame is {frame_desc} "
                        f"made of seamless welded and ground 25x25mm square tube with two rectangular sled-leg end "
                        f"frames and NO corner brackets. Completely open empty floor space between the left and right "
                        f"leg frames with NO bottom center stretcher bar and NO lower horizontal rail connecting the legs. "
                        f"Top surface is {top_desc} — ONE single continuous edge-to-edge rectangular panel INLAID FLUSH "
                        f"INSIDE the 25x25mm outer metal rim so the metal edge visibly frames all four sides with ZERO overhang "
                        f"and ZERO dividing seams."
                    )
                },
                {
                    "type": "obj",
                    "bbox": [0.21, 0.30, 0.42, 0.42],
                    "desc": "Structured minimalist matte black grained leather tote bag with twin rounded top handles fully visible standing upright on the rear-left of the tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.35, 0.22, 0.44, 0.33],
                    "desc": "Pair of clean minimalist low-top cream leather sneakers placed neatly side-by-side on the front-left of the tabletop in front of the black tote bag."
                },
                {
                    "type": "obj",
                    "bbox": [0.36, 0.41, 0.45, 0.54],
                    "desc": "Neatly folded thick cream ribbed knitwear sweater resting flat in the center of the tabletop."
                },
                {
                    "type": "obj",
                    "bbox": [0.41, 0.53, 0.46, 0.61],
                    "desc": "Sleek dark tortoiseshell acetate fashion sunglasses with dark tinted lenses resting neatly on the tabletop beside the folded sweater."
                },
                {
                    "type": "obj",
                    "bbox": [0.40, 0.62, 0.47, 0.78],
                    "desc": "Small shallow matte-black rectangular metal magnetic display tray holding a clean closed minimalist hardcover magazine with no readable text, on the right side of the tabletop."
                }
            ]
        }
    })


def run_one(tag, prompt_text, out_name):
    seed = random.randint(1, 2**31 - 1)
    print(f"=== [{tag}] seed={seed} ===")
    graph = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "ideogram4_fp8_scaled.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "ideogram4_unconditional_fp8_scaled.safetensors", "weight_dtype": "default"}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_fp8_scaled.safetensors", "type": "ideogram4", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "5": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": 1280, "height": 896, "batch_size": 1}},
        "8": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt_text, "clip": ["3", 0]}},
        "9": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["8", 0]}},
        "10": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 5.0}},
        "11": {"class_type": "CFGOverride", "inputs": {"model": ["10", 0], "cfg": 3.0, "start_percent": 0.7, "end_percent": 1.0}},
        "12": {"class_type": "DualModelGuider", "inputs": {"model": ["11", 0], "model_negative": ["2", 0], "positive": ["8", 0], "negative": ["9", 0], "cfg": 5.0}},
        "13": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "14": {"class_type": "BasicScheduler", "inputs": {"model": ["11", 0], "scheduler": "simple", "steps": 28, "denoise": 1.0}},
        "15": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "16": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["15", 0], "guider": ["12", 0], "sampler": ["13", 0], "sigmas": ["14", 0], "latent_image": ["5", 0]}},
        "17": {"class_type": "VAEDecode", "inputs": {"samples": ["16", 0], "vae": ["4", 0]}},
        "18": {"class_type": "SaveImage", "inputs": {"images": ["17", 0], "filename_prefix": f"TBL01_V2_{tag}"}},
    }
    res = post_json("/prompt", {"prompt": graph})
    pid = res.get("prompt_id")
    t0 = time.time()
    while time.time() - t0 < 600:
        hist = get_json(f"/history/{pid}")
        if pid in hist:
            status = hist[pid].get("status", {}).get("status_str")
            imgs = hist[pid].get("outputs", {}).get("18", {}).get("images", [])
            print(f"  [{tag}] finished in {time.time()-t0:.1f}s | status={status}")
            if imgs:
                f = imgs[0]
                src = os.path.join(COMFY_OUT, f.get("subfolder", ""), f["filename"])
                dst = os.path.join(OUT_DIR, out_name)
                shutil.copy2(src, dst)
                print("  SAVED:", dst)
            return
        time.sleep(3)
    print(f"  [{tag}] TIMEOUT")


def main():
    jobs = [
        (
            "CONCRETE",
            make_prompt(
                "brushed stainless steel",
                "a smooth architectural light-grey poured concrete slab",
                "#B5B7B8",
            ),
            "TBL01_COMFY_v2_concrete.png",
        ),
        (
            "OAK",
            make_prompt(
                "brushed stainless steel",
                "a warm natural matte oak wood veneer slab with fine continuous wood grain",
                "#C4A27C",
            ),
            "TBL01_COMFY_v2_oak_veneer.png",
        ),
        (
            "STONE",
            make_prompt(
                "dark charcoal manganese powdercoat steel",
                "a honed natural Carrara marble stone slab with subtle soft grey veining",
                "#E6E3DC",
            ),
            "TBL01_COMFY_v2_stone.png",
        ),
    ]
    for tag, ptxt, fname in jobs:
        run_one(tag, ptxt, fname)


if __name__ == "__main__":
    main()
