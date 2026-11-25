"""Align the edited caption script (data/script.txt) to Whisper word timestamps
(data/transcript_words.json) and write data/captions.json.
Matching is letter-by-letter (punctuation ignored), so every caption word must
be a word that was actually spoken, in order."""
import json, re, sys, pathlib
D = pathlib.Path(__file__).parent / "data"
# spelling fixes applied to the raw ASR text before matching (same spoken word)
FIX = {"אתכם": "איתכם"}
norm = lambda s: re.sub(r"[^א-ת0-9]", "", s)

words = [w for seg in json.load(open(D / "transcript_words.json")) for w in seg["words"]]
for w in words:
    t = norm(w["w"]); w["n"] = FIX.get(t, t)
lines = [l.split("|", 1) for l in open(D / "script.txt", encoding="utf-8")
         if l.strip() and not l.startswith("#")]
caps, i = [], 0
for spk, text in lines:
    target, got, first = norm(text), "", i
    while got != target:
        if i >= len(words) or not target.startswith(got + words[i]["n"]):
            sys.exit(f"Mismatch at line '{text.strip()}': have '{got}', next word '{words[i]['w'] if i < len(words) else 'EOF'}'")
        got += words[i]["n"]; i += 1
    caps.append({"speaker": spk, "text": text.strip(),
                 "start": round(words[first]["s"], 3), "end": round(words[i-1]["e"], 3)})
assert i == len(words), f"{len(words)-i} transcript words not covered"
json.dump(caps, open(D / "captions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(caps)} captions, all {len(words)} words matched")
