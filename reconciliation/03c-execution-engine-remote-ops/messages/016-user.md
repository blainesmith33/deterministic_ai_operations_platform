 5%] Building CXX object ggml/src/CMakeFiles/ggml-base.dir/gguf.cpp.o
[  5%] Building CXX object tools/mtmd/CMakeFiles/llama-minicpmv-cli.dir/deprecation-warning.cpp.o
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml-backend.h:3,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml.c:4:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
/home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/examples/gguf-hash/deps/sha1/sha1.c:20:10: fatal error: stdio.h: No such file or directory
   20 | #include <stdio.h>
      |          ^~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml-backend.h:3,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-backend.cpp:11:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:79: ggml/src/CMakeFiles/ggml-base.dir/ggml.c.o] Error 1
make[2]: *** Waiting for unfinished jobs....
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:121: ggml/src/CMakeFiles/ggml-base.dir/ggml-backend.cpp.o] Error 1
make[2]: *** [examples/gguf-hash/CMakeFiles/sha1.dir/build.make:79: examples/gguf-hash/CMakeFiles/sha1.dir/deps/sha1/sha1.c.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:4002: examples/gguf-hash/CMakeFiles/sha1.dir/all] Error 2
make[1]: *** Waiting for unfinished jobs....
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/examples/gguf-hash/deps/rotate-bits/rotate-bits.h:18,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/examples/gguf-hash/deps/sha256/sha256.c:5:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/vendor/cpp-httplib/httplib.cpp:1:
/home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/vendor/cpp-httplib/httplib.h:248:10: fatal error: arpa/inet.h: No such file or directory
  248 | #include <arpa/inet.h>
      |          ^~~~~~~~~~~~~
compilation terminated.
make[2]: *** [examples/gguf-hash/CMakeFiles/sha256.dir/build.make:79: examples/gguf-hash/CMakeFiles/sha256.dir/deps/sha256/sha256.c.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:4034: examples/gguf-hash/CMakeFiles/sha256.dir/all] Error 2
make[2]: *** [vendor/cpp-httplib/CMakeFiles/cpp-httplib.dir/build.make:79: vendor/cpp-httplib/CMakeFiles/cpp-httplib.dir/httplib.cpp.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:2421: vendor/cpp-httplib/CMakeFiles/cpp-httplib.dir/all] Error 2
In file included from /usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/c++config.h:680,
                 from /usr/include/c++/14.2.1/cstdio:41,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/tools/mtmd/deprecation-warning.cpp:1:
/usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/os_defines.h:39:10: fatal error: features.h: No such file or directory
   39 | #include <features.h>
      |          ^~~~~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml-alloc.h:3,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-alloc.c:1:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
make[2]: *** [tools/mtmd/CMakeFiles/llama-qwen2vl-cli.dir/build.make:79: tools/mtmd/CMakeFiles/llama-qwen2vl-cli.dir/deprecation-warning.cpp.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:5446: tools/mtmd/CMakeFiles/llama-qwen2vl-cli.dir/all] Error 2
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-threading.h:3,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-threading.cpp:1:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:107: ggml/src/CMakeFiles/ggml-base.dir/ggml-alloc.c.o] Error 1
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-impl.h:5,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml.cpp:1:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-common.h:438,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-quants.c:2:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:149: ggml/src/CMakeFiles/ggml-base.dir/ggml-threading.cpp.o] Error 1
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:93: ggml/src/CMakeFiles/ggml-base.dir/ggml.cpp.o] Error 1
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:163: ggml/src/CMakeFiles/ggml-base.dir/ggml-quants.c.o] Error 1
In file included from /usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/c++config.h:680,
                 from /usr/include/c++/14.2.1/cstdio:41,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/tools/mtmd/deprecation-warning.cpp:1:
/usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/os_defines.h:39:10: fatal error: features.h: No such file or directory
   39 | #include <features.h>
      |          ^~~~~~~~~~~~
compilation terminated.
In file included from /usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/c++config.h:680,
                 from /usr/include/c++/14.2.1/cstdio:41,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/tools/mtmd/deprecation-warning.cpp:1:
/usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/os_defines.h:39:10: fatal error: features.h: No such file or directory
   39 | #include <features.h>
      |          ^~~~~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/examples/gguf-hash/deps/xxhash/xxhash.h:595,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/examples/gguf-hash/deps/xxhash/xxhash.c:42:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
make[2]: *** [tools/mtmd/CMakeFiles/llama-minicpmv-cli.dir/build.make:79: tools/mtmd/CMakeFiles/llama-minicpmv-cli.dir/deprecation-warning.cpp.o] Error 1
make[2]: *** [tools/mtmd/CMakeFiles/llama-llava-cli.dir/build.make:79: tools/mtmd/CMakeFiles/llama-llava-cli.dir/deprecation-warning.cpp.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:5350: tools/mtmd/CMakeFiles/llama-llava-cli.dir/all] Error 2
make[1]: *** [CMakeFiles/Makefile2:5414: tools/mtmd/CMakeFiles/llama-minicpmv-cli.dir/all] Error 2
make[2]: *** [examples/gguf-hash/CMakeFiles/xxhash.dir/build.make:79: examples/gguf-hash/CMakeFiles/xxhash.dir/deps/xxhash/xxhash.c.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:3970: examples/gguf-hash/CMakeFiles/xxhash.dir/all] Error 2
In file included from /usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/c++config.h:680,
                 from /usr/include/c++/14.2.1/cstdio:41,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/tools/mtmd/deprecation-warning.cpp:1:
/usr/include/c++/14.2.1/x86_64-pc-linux-gnu/bits/os_defines.h:39:10: fatal error: features.h: No such file or directory
   39 | #include <features.h>
      |          ^~~~~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/gguf.cpp:1:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
In file included from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml.h:213,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/../include/ggml-opt.h:9,
                 from /home/deck/ai-computer-diagnostician/ai-agent/vendor/llama.cpp/ggml/src/ggml-opt.cpp:1:
/usr/lib/gcc/x86_64-pc-linux-gnu/14.2.1/include/stdint.h:9:16: fatal error: stdint.h: No such file or directory
    9 | # include_next <stdint.h>
      |                ^~~~~~~~~~
compilation terminated.
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:177: ggml/src/CMakeFiles/ggml-base.dir/gguf.cpp.o] Error 1
make[2]: *** [tools/mtmd/CMakeFiles/llama-gemma3-cli.dir/build.make:79: tools/mtmd/CMakeFiles/llama-gemma3-cli.dir/deprecation-warning.cpp.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:5382: tools/mtmd/CMakeFiles/llama-gemma3-cli.dir/all] Error 2
make[2]: *** [ggml/src/CMakeFiles/ggml-base.dir/build.make:135: ggml/src/CMakeFiles/ggml-base.dir/ggml-opt.cpp.o] Error 1
make[1]: *** [CMakeFiles/Makefile2:2221: ggml/src/CMakeFiles/ggml-base.dir/all] Error 2
[  5%] Built target build_info
make: *** [Makefile:146: all] Error 2
(2)(deck@steamdeck llama.cpp)$ 