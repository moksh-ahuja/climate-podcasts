"""Third tries, aimed at what the live episode has and the samples lack: it is spoken about a fifth faster, with more change of pace,
and its pitch moves more than MOSS-TTSD's and less than Drama 3's. Sample voices are made up from descriptions by Breeze TTS 2;
of several, the pair nearest the live delivery is kept. Then each dialogue model makes several takes."""
import json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, parselmouth, soundfile as sf
from huggingface_hub import hf_hub_download
from passage import TURNS
which = sys.argv[1]
out = Path("out"); out.mkdir(exist_ok=True)
cli = next(p for p in Path("/tmp/a/build").rglob("audiocpp_cli") if p.is_file())
def run(path, *args):
    t = time.time()
    r = subprocess.run([str(cli), "--backend", "cpu", "--threads", str(os.cpu_count()), *args, "--out", str(path)], capture_output=True, text=True)
    if r.returncode or not Path(path).exists(): print(path, "FAILED", r.returncode, r.stdout[-1200:], r.stderr[-2000:], flush=True); return False
    s = sf.info(str(path)).duration; print(f"{path}: {s:.1f} s of speech in {time.time() - t:.0f} s", flush=True); return True
def move(path):
    """How far the pitch moves, in semitones."""
    f = parselmouth.Sound(str(path)).to_pitch_ac(0.01, 75, pitch_ceiling=450).selected_array["frequency"]; f = f[f > 0]
    st = 12 * np.log2(f / np.median(f)); return float(np.std(st[abs(st) < 11])), float(np.median(f))
DESIGN = {
    "NAINA": "An Indian woman, early thirties, educated Delhi accent, natural Indian English rhythm. Podcast host in an unscripted chat with a friend. Quick, fluent and energetic, she runs words together, speeds up when excited and slows for the point that matters. Medium pitch, bright and close to the microphone. Not an announcer, not acting.",
    "KABIR": "An Indian man, mid thirties, educated Mumbai accent, natural Indian English rhythm. Podcast host in an unscripted chat with a friend. Quick, easy and dry-witted, he thinks aloud, speeds through the obvious bits and leans on the word he doubts. Low, warm voice, close to the microphone. Not an announcer, not acting.",
}
REF = {
    "NAINA": "No no, wait, that's the thing, right? Everyone looks at how much got built. Nobody goes back and asks, is it actually running? And when these people went and checked, some of them were off for hours, in the middle of the day!",
    "KABIR": "Okay, but hang on, hours? Like, every day? Because see, if it's once a month, fine, things break, I get it. But if it's happening every other afternoon, then somebody's losing real money there, no?",
}
SYL = {"NAINA": 53, "KABIR": 51}
breeze = hf_hub_download("audio-cpp/audio.cpp-gguf", "Breeze-TTS-2-GGUF/breeze-tts-2-q8_0.gguf", local_dir="/tmp/m")
ref = {}
for who in REF:
    best = None
    for seed in range(1, 7):
        p = Path(f"/tmp/{who}-{seed}.wav")
        if not run(p, "--task", "vdes", "--family", "breeze_tts", "--model", breeze, "--text", REF[who], "--request-option", "instruct=" + DESIGN[who],
                   "--request-option", "guidance_scale=1.8", "--request-option", f"seed={seed}"): continue
        pace, (sd, hz) = SYL[who] / sf.info(str(p)).duration, move(p)
        miss = abs(pace - 4.9) + abs(sd - 3.4) * .6 + (1 if (hz < 165) == (who == "NAINA") else 0)
        print(who, seed, f"pace {pace:.2f} pitch moves {sd:.2f} at {hz:.0f} Hz, miss {miss:.2f}", flush=True)
        if best is None or miss < best[0]: best = (miss, p)
    x, sr = sf.read(best[1]); ref[who] = f"out/{which}-ref-{who}.wav"; sf.write(ref[who], x, sr); print("kept", who, best[1].name, flush=True)
Path(breeze).unlink()
if which == "moss3":
    m = hf_hub_download("christopherthompson81/MOSS-TTSD-GGUF", "moss_ttsd_q8_0_codec_f16.gguf", local_dir="/tmp/m"); n = {"NAINA": 1, "KABIR": 2}
    for take in (1, 2, 3):
        run(out / f"moss3-take{take}.wav", "--task", "clon", "--family", "moss_ttsd", "--model", m, "--language", "English", "--seed", str(take), "--request-option", f"voice_samples={ref['NAINA']},{ref['KABIR']}",
            "--request-option", f"reference_text=[S1] {REF['NAINA']} [S2] {REF['KABIR']}", "--text", " ".join(f"[S{n[w]}] {t}" for w, t in TURNS))
else:
    m = hf_hub_download("Jmica/Drama-3-GGUF", "drama-3-backbone-8bit-experts-Q2_K.gguf", local_dir="/tmp/m"); n = {"NAINA": 0, "KABIR": 1}
    how = ["[chatting quickly with a friend, intrigued]", "[quick reply, thinking aloud]", "[quick and warm, agreeing, then explaining easily]", "[quick, dry, not convinced]"]
    refs = json.dumps([{"text": f"<|speaker:{n[w]}|> {REF[w]}", "audio_path": ref[w]} for w in n])
    for take, heat in ((1, "0.8"), (2, "0.8"), (3, "0.9")):
        run(out / f"drama3b-take{take}.wav", "--task", "tts", "--family", "fish_drama3", "--model", m, "--seed", str(take), "--text", "\n".join(f"<|speaker:{n[w]}|> {h} {t}" for (w, t), h in zip(TURNS, how)),
            "--request-option", "multi_reference_cond=" + refs, "--request-option", "text_chunk_size=400", "--request-option", "max_tokens=1024", "--request-option", f"temperature={heat}",
            "--session-option", "fish_drama3.context_length=4096", "--session-option", "moe_cpu_expert_layers=40", "--session-option", "moe_cpu_expert_mmap=true")
