import sys
from huggingface_hub import snapshot_download

BASE = r"D:\AI_tools\opencode\Game_project\bonsai_test\models"

print("=== Qwen3.8 UD-Q4_K_M (16.56GB) ===", flush=True)
p1 = snapshot_download(
    "unsloth/Qwen3.8-27B-GGUF",
    allow_patterns=["Qwen3.8-27B-UD-Q4_K_M.gguf"],
    local_dir=BASE + r"\qwen38",
    max_workers=4,
)
print("qwen38 done:", p1, flush=True)

print("=== Qwen4 IQ3_XXS + Q8 ngram (37.3GB) ===", flush=True)
p2 = snapshot_download(
    "ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF",
    allow_patterns=[
        "Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf",
        "ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf",
    ],
    local_dir=BASE + r"\qwen4",
    max_workers=4,
)
print("qwen4 done:", p2, flush=True)
print("ALL DONE", flush=True)
