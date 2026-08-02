# Embedded upstream revision

This directory is vendored to keep builds independent of recursive Git network access.

- clap-juce-extensions: `54b3c3268ab6721a7afeef813c9e1ce43a3d0fcd` (2026-07-22)
- clap: `29ffcc273be7c7c651f6c9953b99e69700e2387a` (CLAP 1.2.7)
- clap-helpers: `a61bcdf0ecc2c8db1e80bfe8bf9cb7e8d9fd2bbc`

Local changes in `src/wrapper/clap-juce-wrapper.cpp`:

- Windows physical-pixel DPI fallback for hosts that do not call `guiSetScale()`.
- Parent-HWND DPI correction for mixed-DPI monitor setups.
- A 1x native-peer boundary on Windows and Linux X11 so CLAP physical coordinates are not scaled twice.

The metadata null-termination fix and JUCE 9 macOS attachment branch are taken directly from the upstream revision above.
