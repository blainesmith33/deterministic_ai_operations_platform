Understood. Stay in execution mode.

SteamOS root filesystem is read-only by default. You must unlock it before pacman can install anything.

Run:

```bash
sudo steamos-readonly disable
```

Then install tools:

```bash
sudo pacman -S --needed base-devel cmake ninja
```

After it finishes, **re-lock the filesystem** (important):

```bash
sudo steamos-readonly enable
```

Then rebuild:

```bash
cd ~/ai-computer-diagnostician/vendor/llama.cpp
rm -rf build
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

Paste the first failure output verbatim.