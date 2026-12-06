# AILinux App brand

The approved neon-green/cyan network emblem (2026-12-06) is the source for the unified AILinux App launcher and package artwork. The original uploaded bytes are retained as `ailinux-neon-original.webp` (WebP content, SHA-256 `fda65eef1906791c4866d3c27c809a76480fbd14a55cad545c9b8702ad02a688`).

Run `python3 scripts/generate_app_icons.py` from the repository root with Pillow installed. This regenerates the PNG master, desktop PNG/ICO/SVG, Android legacy/adaptive resources and iOS catalog images. SVG exports are self-contained raster wrappers, not vector tracings. The adaptive Android artwork is inset for launcher masks. Legacy favicon remains unchanged for compatibility.
