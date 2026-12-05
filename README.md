# SignWave

**Let your hands talk.**

SignWave is a two-way sign language interpreter that fits in your hand. Sign to its camera and it speaks the sentence out loud; speak to it and the reply appears as signs and captions. It runs on the ESP-Mosaico (ESP32-S31).

Built by **The Minions** for the **ATOX × TAMAPUSC Malaysia AI Hackathon 2026** (APU, Kuala Lumpur).

## 🔗 Links

| | |
|---|---|
| 🌐 **Website** | **[signwave-orpin.vercel.app](https://signwave-orpin.vercel.app)** |
| 🎬 **Demo video** | *coming soon* |

## What is in this repository

This repository is the SignWave product website: one static page, no build step.

```
index.html              the whole page (HTML, CSS and a little JavaScript)
assets/                 images and the logo used by the page
src/build_images.py     rebuilds the device pictures (puts the signing girl on the device screen)
src/girl-signing.png    the on-screen picture used by build_images.py
```

Run it locally by opening `index.html` in a browser.

## Prior work and credits

- **SignWave builds on BiCara**, our sign-to-voice device from the Physical AI Hackathon Malaysia (28 Nov 2026). The numbers on the page (24 signs, 0.68 s from sign to voice) were measured on that prototype.
- **ESP-Mosaico** hardware by Espressif. The hand, board and module photos are adapted from Espressif's ESP-Mosaico product images.
- The girl shown on the device screen is **AI-generated** (Canva).
- Statistics: The Star, 2 Oct 2025, *"Only 60 interpreters for 44,000 deaf Malaysians"*.
