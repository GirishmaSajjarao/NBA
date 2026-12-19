import os
os.environ["HF_HUB_DISABLE_XET"]="1"
from huggingface_hub import snapshot_download
snapshot_download("sentence-transformers/all-MiniLM-L6-v2",local_dir="storage/minilm",allow_patterns=["*.json","vocab.txt","model.safetensors"],max_workers=2)
