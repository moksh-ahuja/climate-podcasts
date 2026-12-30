"""Second tries: MOSS-TTSD with livelier sample voices, and Drama 3 with other takes and with its own voices. The sample voices were made up by Breeze TTS 2."""
import json, os, subprocess, sys, time
from pathlib import Path
import soundfile as sf
from huggingface_hub import hf_hub_download
from passage import TURNS
which, seed, extra = sys.argv[1], sys.argv[2], sys.argv[3]
out = Path("out"); out.mkdir(exist_ok=True)
cli = next(p for p in Path("/tmp/a/build").rglob("audiocpp_cli") if p.is_file())
REF = {
    "NAINA": "So I went back to the numbers last night, and honestly? They surprised me. The plant looked fine on paper. But when you check what it actually earned, month by month, the story changes completely!",
    "KABIR": "Hang on, hang on. Who is actually paying for that? Because if the answer is the farmer, then I really don't think we should call it a success yet. Let's slow down and look at it properly.",
}
ref = {w: f"voice-options/results/s2pro-ref-{w}.wav" for w in REF}
if which.startswith("moss"):
    m = hf_hub_download("christopherthompson81/MOSS-TTSD-GGUF", "moss_ttsd_q8_0_codec_f16.gguf", local_dir="/tmp/m")
    n = {"NAINA": 1, "KABIR": 2}
    args = ["--task", "clon", "--family", "moss_ttsd", "--language", "English", "--request-option", f"voice_samples={ref['NAINA']},{ref['KABIR']}", "--request-option", f"temperature={extra}",
            "--request-option", f"reference_text=[S1] {REF['NAINA']} [S2] {REF['KABIR']}", "--text", " ".join(f"[S{n[w]}] {t}" for w, t in TURNS)]
else:
    m = hf_hub_download("Jmica/Drama-3-GGUF", "drama-3-backbone-8bit-experts-Q2_K.gguf", local_dir="/tmp/m")
    n = {"NAINA": 0, "KABIR": 1}
    how = ["[intrigued, telling a friend a puzzle]", "[surprised, then thinking aloud]", "[warmly granting the point, then explaining]", "[pushing back good-naturedly]"]
    if extra == "own": how = [f"[{'Indian woman' if w == 'NAINA' else 'Indian man'}, natural Indian English accent, {h[1:]}" for (w, _), h in zip(TURNS, how)]
    args = ["--task", "tts", "--family", "fish_drama3", "--text", "\n".join(f"<|speaker:{n[w]}|> {h} {t}" for (w, t), h in zip(TURNS, how)),
            "--request-option", "text_chunk_size=400", "--request-option", "max_tokens=1024", "--session-option", "fish_drama3.context_length=4096",
            "--session-option", "moe_cpu_expert_layers=40", "--session-option", "moe_cpu_expert_mmap=true"]
    if extra != "own": args += ["--request-option", "multi_reference_cond=" + json.dumps([{"text": f"<|speaker:{n[w]}|> {REF[w]}", "audio_path": ref[w]} for w in n])]
path, t = out / f"{which}-0.wav", time.time()
r = subprocess.run([str(cli), "--backend", "cpu", "--threads", str(os.cpu_count()), "--model", m, "--seed", seed, *args, "--out", str(path)], capture_output=True, text=True)
if r.returncode or not path.exists(): print("FAILED", r.returncode, r.stdout[-1500:], r.stderr[-2500:]); sys.exit(1)
s = sf.info(str(path)).duration
print(f"{which}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
