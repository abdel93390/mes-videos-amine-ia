#!/usr/bin/env bash
# Installe MuseTalk 1.5 (lèvres IA, licence MIT) pour la machine de la session, sans carte graphique (environ 2 min).
# Utilise l'environnement de l'IA de netteté (~/.cache/sr/env, torch) : lancer d'abord outils/ia-nettete/installer.sh si besoin.
set -e
M=~/.cache/musetalk; mkdir -p $M; cd $M
[ -d repo ] || git clone -q --depth 1 https://github.com/TMElyralab/MuseTalk.git repo
P=~/.cache/sr/env/bin
$P/pip -q install diffusers==0.30.3 transformers==4.46.3 accelerate librosa einops omegaconf opencv-python-headless soundfile huggingface_hub
$P/python -c "import torchvision" 2>/dev/null || $P/pip -q install --no-deps "torchvision==0.29.2+cpu" --index-url https://download.pytorch.org/whl/cpu
cd repo && $P/python - <<'PY'
from huggingface_hub import hf_hub_download
for repo,f,d in [('TMElyralab/MuseTalk','musetalkV15/musetalk.json','models'),('TMElyralab/MuseTalk','musetalkV15/unet.pth','models'),
                 ('stabilityai/sd-vae-ft-mse','config.json','models/sd-vae'),('stabilityai/sd-vae-ft-mse','diffusion_pytorch_model.bin','models/sd-vae'),
                 ('openai/whisper-tiny','config.json','models/whisper'),('openai/whisper-tiny','pytorch_model.bin','models/whisper'),('openai/whisper-tiny','preprocessor_config.json','models/whisper'),
                 ('opencv/face_detection_yunet','face_detection_yunet_2023mar.onnx','..')]:
    hf_hub_download(repo,f,local_dir=d)
print('MuseTalk prêt')
PY
