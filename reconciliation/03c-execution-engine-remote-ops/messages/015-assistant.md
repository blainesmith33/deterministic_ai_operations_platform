Good. Toolchain installed.

Now rebuild llama.cpp.

Run:

```bash
cd ~/ai-computer-diagnostician/vendor/llama.cpp
rm -rf build
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

When it finishes, verify binary:

```bash
./build/bin/llama-server --version
```

Paste the output.