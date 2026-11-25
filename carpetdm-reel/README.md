# CarpetDM – voice-message Reel

Renders a 1080×1920, 30 fps Instagram Reel from the call recording and the workshop photo,
in the style of the reference reel (hanging bars at the top, voice-message card with a live
waveform, bold outlined captions under the card).

```bash
pip install numpy pillow          # Pillow must have libraqm (Hebrew RTL shaping)
python3 make_reel.py --audio input/Carpet_DM.m4a --image input/workshop.jpg --out ../output/carpetdm-reel.mp4
```

- `data/transcript_words.json` – word timestamps (Whisper, `ivrit-ai/whisper-large-v3-turbo-ct2`).
- `data/script.txt` – caption lines + speaker (`C` customer, `O` workshop owner). Edit here.
- `align_captions.py` – matches every caption to the spoken words (fails if a word wasn't said) → `data/captions.json`.
- Customer captions: black with white outline. Owner captions: white with turquoise outline.
- Audio is the original recording, full length, no music/SFX; only re-encoded to AAC.
