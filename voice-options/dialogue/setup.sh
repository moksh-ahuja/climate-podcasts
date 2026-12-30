# Builds only the two dialogue models of audio.cpp, and fetches Indian English sample voices that may be used for speech synthesis:
# CMU ARCTIC (free for any use) and the Indian English voice that ships with VibeVoice (MIT).
set -e
git init -q /tmp/a && cd /tmp/a && git fetch -q --depth 1 https://github.com/0xShug0/audio.cpp ac5143b2c7a21e72885d7d9bd13ce05fd314e3fd && git checkout -q FETCH_HEAD
s=$(date +%s)
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAUDIOCPP_MODEL_SET=custom -DAUDIOCPP_MODELS=vibevoice,moss_ttsd > /tmp/cmake.txt 2>&1 || { tail -40 /tmp/cmake.txt; exit 1; }
cmake --build build -j4 --target audiocpp_cli > /tmp/build.txt 2>&1 || { tail -60 /tmp/build.txt; exit 1; }
echo "built in $(( $(date +%s) - s )) s"
mkdir -p /tmp/refs && cd /tmp/refs
curl -sfL -o samuel.wav https://raw.githubusercontent.com/vibevoice-community/VibeVoice/7ee64ab809760e08344ef7eca3ce056553152198/demo/voices/in-Samuel_man.wav
for v in slp ksp; do curl -sfL "http://festvox.org/cmu_arctic/packed/cmu_us_${v}_arctic.tar.bz2" | tar xj; done
ls; cat cmu_us_slp_arctic/COPYING cmu_us_ksp_arctic/COPYING | head -60; head -30 cmu_us_slp_arctic/README cmu_us_ksp_arctic/README || true
