Good. Root cause found.

cmake is not installed on the re-imaged SteamOS.

Install build deps:

```bash
sudo pacman -S --needed base-devel cmake ninja
```

When that finishes, rerun:

```bash
cd ~/ai-computer-diagnostician/vendor/llama.cpp
rm -rf build
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

Paste the first error if any command fails.