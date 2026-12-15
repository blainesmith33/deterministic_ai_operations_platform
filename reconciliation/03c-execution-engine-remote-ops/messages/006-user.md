(1)(deck@steamdeck ai-agent)$ cd vendor/llama.cpp
rm -rf build
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
bash: cmake: command not found
bash: cmake: command not found
(127)(deck@steamdeck llama.cpp)$ 