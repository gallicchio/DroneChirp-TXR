# brain-tools (Opal Kelly), vendored for the SmartVIO test

From <https://github.com/SYZYGYfpga/brain-tools>, commit c9408737d503157a56a7d0e1469d90f93877e5fa (2022-03-11);
MIT licence (`LICENSE`).  Unmodified copies of `src/smartvio-brain.cpp` (the Brain-1's SmartVIO controller),
`src/syzygy.c`, `include/syzygy.h` (the szg library it uses) and `include/json.hpp` (nlohmann/json, MIT, which
smartvio-brain.cpp includes).  `test/smartvio_shim.c` runs them against the simulated pod; see `test/run_smartvio.py`.
