# Changelog

## v1.8.2

YAYMP 1.8.2 fixes a crash on macOS 27. Plugging in headphones or adding a virtual audio device could make the player quit, even with playback paused.

The Mac build updates libmpv from 0.41.0 to 0.42.0. If audio setup failed, the old version kept listening for device changes and could access memory it had already freed. [The fix in libmpv](https://github.com/mpv-player/mpv/pull/18383) removes that listener when setup fails.

The app also bundles both Brotli libraries that libmpv needs, so it can load them on Macs without Homebrew.

### Playback and My Wave

- If Yandex Music returns an error or no usable link for a lossless track, YAYMP now tries the v2 file-info API before falling back to MP3. This also covers a 403 response from the first API.
- If you turn on "Less AI music", YAYMP sends that preference with each My Wave request, including when it loads more tracks or restores a session. YAYMP now requires `yandex-music` 3.2.2 or newer to set these headers per request.

### Downloads

- On a Mac with Apple silicon, download the arm64 ZIP.
- On Windows, choose the installer or the portable ZIP.
- On Linux (x86_64), make the AppImage executable and run it.

[Full changelog](https://github.com/mrartanis/yaymp/compare/v1.8.1...v1.8.2)
