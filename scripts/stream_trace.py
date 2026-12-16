"""Log the arrival time of every streamed chunk and compute vLLM-Omni's continuity metric.
Run it inside the recipe's environment while the server is running. usage: stream_trace.py OUT_DIR ROUNDS"""
import hashlib, importlib.util, json, pathlib, sys, time, urllib.request, wave
import bench as b
from importlib.metadata import distribution
root = json.loads(distribution('vllm-omni').read_text('direct_url.json'))['url'].removeprefix('file://')
spec = importlib.util.spec_from_file_location('audio_continuity', f'{root}/vllm_omni/benchmarks/audio_continuity.py')
mod = importlib.util.module_from_spec(spec); sys.modules['audio_continuity'] = mod; spec.loader.exec_module(mod)
CASES = {'en_short': b.CASES['en_stream'], 'zh_short': b.CASES['zh_stream'],
         'en_long': dict(b.CASES['en_stream'], input=b.EN_LONG), 'zh_long': dict(b.CASES['zh_stream'], input=b.ZH_LONG)}
def ask(body):
    rq = urllib.request.Request(b.URL, json.dumps(body).encode(), {'Content-Type': 'application/json'}); t = time.perf_counter(); ch = []; data = []
    with urllib.request.urlopen(rq, timeout=900) as r:
        code = r.status
        while True:
            x = r.read1(1 << 20)
            if not x: break
            at = time.perf_counter() - t; data.append(x)
            if ch and at - ch[-1][0] < 0.005: ch[-1] = [at, ch[-1][1] + len(x)]      # pieces of one chunk
            else: ch.append([at, len(x)])
    pcm = b''.join(data); sec = len(pcm) / 48000; c = mod.compute_continuity_stats([a for a, _ in ch], [n for _, n in ch], 24000)
    start = have = 0.0
    for at, n in ch: start = max(start, at - have); have += n / 48000
    return pcm, dict(status=code, audio_s=sec, e2e_s=round(ch[-1][0], 4), audio_rtf=round(ch[-1][0] / sec, 4), audio_ttfp_s=round(ch[0][0], 4), audio_underrun_s=round(c.max_underrun_s, 4),
                     underrun_events=c.underrun_event_count, audio_continuity_ok=c.is_continuous, earliest_gap_free_start_s=round(start, 4), chunks=[[round(a, 4), n] for a, n in ch], pcm_sha256=hashlib.sha256(pcm).hexdigest())
if __name__ == '__main__':
    out, rounds = pathlib.Path(sys.argv[1]), int(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); ask(CASES['en_short']); rows = []
    for i in range(rounds):
        for n, body in CASES.items():
            pcm, r = ask(body); rows.append(dict(case=n, round=i, **r))
            if i == 0:
                with wave.open(str(out / f'{n}_stream.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    (out / 'stream-trace.json').write_text(json.dumps(rows, indent=1))
    for r in rows: print(r['case'], {k: r[k] for k in ('audio_s', 'audio_ttfp_s', 'audio_rtf', 'audio_underrun_s', 'audio_continuity_ok', 'earliest_gap_free_start_s')})
