"""Sequential requests against a running server: wall time, first byte, audio length, hash. Standard library only.
usage: bench.py OUT_DIR ROUNDS"""
import hashlib, io, json, pathlib, statistics as st, sys, time, urllib.request, wave
URL = 'http://127.0.0.1:8091/v1/audio/speech'
EN = 'Hello, this is Qwen3-TTS running on an Apple M4.'
ZH = '你好，这是在苹果 M4 上运行的语音合成测试。'
EN_LONG = 'The old lighthouse keeper climbed the stairs every evening, counting each step as he went. When he reached the top, he lit the lamp and watched the ships pass slowly in the dark. Nobody had asked him to stay, but he could not imagine the coast without that small, steady light. The last word of this test is sunflower.'
ZH_LONG = '清晨的公园里很安静，只有几只小鸟在树上唱歌。老人慢慢地打着太极拳，孩子们追着风筝跑过草地。卖豆浆的小店刚刚开门，热气从窗口飘出来。这段测试的最后一个词是向日葵。'
S = dict(response_format='pcm', stream=True, stream_format='audio')
CASES = {'en_short': dict(input=EN, voice='ryan', language='English', response_format='wav'), 'zh_short': dict(input=ZH, voice='vivian', language='Chinese', response_format='wav'),
         'en_long': dict(input=EN_LONG, voice='ryan', language='English', response_format='wav'), 'zh_long': dict(input=ZH_LONG, voice='vivian', language='Chinese', response_format='wav'),
         'en_stream': dict(input=EN, voice='ryan', language='English', **S), 'zh_stream': dict(input=ZH, voice='vivian', language='Chinese', **S)}
def ask(body):
    rq = urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json'}); t = time.perf_counter(); parts = []
    with urllib.request.urlopen(rq, timeout=900) as r:
        while True:
            b = r.read1(1 << 20)
            if not b: break
            parts.append((time.perf_counter() - t, len(b), b))
        head = {k.lower(): v for k, v in r.headers.items()}; code = r.status
    data = b''.join(p[2] for p in parts)
    if body['response_format'] == 'wav': w = wave.open(io.BytesIO(data)); fmt = (w.getframerate(), w.getnchannels(), w.getsampwidth() * 8); pcm = w.readframes(w.getnframes())
    else: fmt = (int(head.get('x-audio-sample-rate', 0)), int(head.get('x-audio-channels', 0)), 16); pcm = data
    sec = len(pcm) / 2 / 24000; have = start = 0.0
    for at, n, _ in parts: start = max(start, at - have); have += n / 48000      # earliest gap-free playback start
    return data, pcm, dict(status=code, wall=parts[-1][0], first=parts[0][0], first_audio_ms=parts[0][1] / 48, smooth_start=start, audio=sec, fmt=fmt, truncated=head.get('x-audio-truncated'), sha=hashlib.sha256(data).hexdigest(), pcm_sha=hashlib.sha256(pcm).hexdigest())
if __name__ == '__main__':
    out, rounds = pathlib.Path(sys.argv[1]), int(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); rows = []
    for i in range(rounds):
        for name, body in CASES.items():
            data, pcm, r = ask(body); rows.append(dict(case=name, round=i, **r))
            if i == 0: (out / f'{name}.{body["response_format"]}').write_bytes(data)
    (out / 'bench.json').write_text(json.dumps(rows, indent=1))
    for name in CASES:
        g = [r for r in rows if r['case'] == name]; w = [r['wall'] for r in g]; a = g[0]['audio']
        print(f"{name:10} n={len(g)} ok={all(r['status'] == 200 for r in g)} fmt={g[0]['fmt']} trunc={g[0]['truncated']} audio={a:.2f}s wall median {st.median(w):.2f} ({min(w):.2f}-{max(w):.2f}) RTF {st.median(w)/a:.2f} ({min(w)/a:.3f}-{max(w)/a:.3f}) first {st.median(r['first'] for r in g):.3f} ({min(r['first'] for r in g):.3f}-{max(r['first'] for r in g):.3f}) hashes={len({r['sha'] for r in g})}", end='')
        print(f" smooth_start {min(r['smooth_start'] for r in g):.2f}-{max(r['smooth_start'] for r in g):.2f}" if 'stream' in name else '')
    h = lambda c: next(r['pcm_sha'] for r in rows if r['case'] == c)
    print('streamed PCM equals WAV samples: en', h('en_stream') == h('en_short'), 'zh', h('zh_stream') == h('zh_short'))
