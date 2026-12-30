# Builds the parts of audio.cpp that the expressive models need, and makes room for a 16 GB model.
set -e
sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/.ghcup /opt/hostedtoolcache/CodeQL
sudo fallocate -l 12G /swap2 && sudo chmod 600 /swap2 && sudo mkswap /swap2 > /dev/null && sudo swapon /swap2
git init -q /tmp/a && cd /tmp/a && git fetch -q --depth 1 https://github.com/0xShug0/audio.cpp ac5143b2c7a21e72885d7d9bd13ce05fd314e3fd && git checkout -q FETCH_HEAD
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAUDIOCPP_MODEL_SET=custom -DAUDIOCPP_MODELS="$1" > /tmp/cmake.txt 2>&1 || { tail -40 /tmp/cmake.txt; exit 1; }
cmake --build build -j4 --target audiocpp_cli > /tmp/build.txt 2>&1 || { tail -60 /tmp/build.txt; exit 1; }
free -g; df -h / | tail -1
