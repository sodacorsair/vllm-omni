"""Send the same four short requests one by one, then all at once. usage: concurrent_requests.py OUT_DIR ROUNDS"""
import concurrent.futures as cf, pathlib, sys, time
from bench import ask
W = dict(response_format='wav')
T = {'train': dict(input='The train to the coast leaves at seven in the morning.', voice='ryan', language='English', **W), 'plants': dict(input='Please remember to water the plants on the balcony.', voice='ryan', language='English', **W),
     'hotpot': dict(input='今天晚上我们去吃火锅，好不好？', voice='vivian', language='Chinese', **W), 'window': dict(input='请把窗户关上，外面开始下雨了。', voice='vivian', language='Chinese', **W)}
if __name__ == '__main__':
    out, rounds = pathlib.Path(sys.argv[1]), int(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); alone = [ask(b)[2] for b in T.values()]
    print(f"one by one: {sum(a['wall'] for a in alone):.2f} s for {sum(a['audio'] for a in alone):.2f} s of audio")
    for k in range(rounds):
        t = time.perf_counter()
        with cf.ThreadPoolExecutor(4) as ex: rs = list(ex.map(ask, T.values()))
        total = time.perf_counter() - t
        for n, (d, _, _) in zip(T, rs): (out / f'round{k+1}-{n}.wav').write_bytes(d)
        print(f"round {k+1}: {total:.2f} s for {sum(r['audio'] for _, _, r in rs):.2f} s of audio; all HTTP 200: {all(r['status'] == 200 for _, _, r in rs)}; truncated: {[r['truncated'] for _, _, r in rs]}; same bytes as one by one: {[r['sha'] == a['sha'] for (_, _, r), a in zip(rs, alone)]}")
