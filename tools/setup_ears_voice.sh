#!/usr/bin/env bash
# Free local "ears" and voice for the studio (no API keys):
#  - Kokoro TTS (kokoro-onnx, Apache-2.0 model): tools/models/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}
#  - PANNs Cnn14 AudioSet tagger (527 sound classes: instruments, genres, moods, speech): ~/panns_data/
#  - librosa (tempo, key, spectrum)
# Run once in the terminal panel (downloads are blocked inside Claude's sandbox): bash tools/setup_ears_voice.sh
set -e
cd "$(dirname "$0")/.."
source tools/env.sh >/dev/null
uv pip install --python "$(command -v python)" kokoro-onnx soundfile librosa panns_inference torch
mkdir -p tools/models/kokoro "$HOME/panns_data"
K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s tools/models/kokoro/kokoro-v1.0.onnx ] || curl -L --fail -o tools/models/kokoro/kokoro-v1.0.onnx "$K/kokoro-v1.0.onnx"
[ -s tools/models/kokoro/voices-v1.0.bin ] || curl -L --fail -o tools/models/kokoro/voices-v1.0.bin "$K/voices-v1.0.bin"
[ -s "$HOME/panns_data/Cnn14_mAP=0.431.pth" ] || curl -L --fail -o "$HOME/panns_data/Cnn14_mAP=0.431.pth" "https://zenodo.org/record/3987831/files/Cnn14_mAP%3D0.431.pth?download=1"
[ -s "$HOME/panns_data/class_labels_indices.csv" ] || curl -L --fail -o "$HOME/panns_data/class_labels_indices.csv" "http://storage.googleapis.com/us_audioset/youtube_corpus/v1/csv/class_labels_indices.csv"
ls -la tools/models/kokoro "$HOME/panns_data"
python -c "import kokoro_onnx, librosa, panns_inference; print('ears + voice ready')"
