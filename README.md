# Test records for the Qwen3-TTS recipe on Apple M4

Audio samples and raw measurements behind `recipes/Qwen/Qwen3-TTS-Apple-M4-24GB.md` in
[vllm-project/vllm-omni](https://github.com/vllm-project/vllm-omni). All audio is generated
speech from `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice`, revision
`85e237c12c027371202489a0ec509ded67b5e4b5`, recorded on 2026-12-16 on one MacBook Pro
(Apple M4, 24 GB). See [environment.txt](environment.txt) for the package versions.

## Audio

[requests.json](requests.json) has the exact request for every clip.

| Clip | Voice | Content |
| --- | --- | --- |
| [english.wav](audio/english.wav), [chinese.wav](audio/chinese.wav) | `ryan`, `vivian` | The recipe's two example sentences |
| [english-long.wav](audio/english-long.wav), [chinese-long.wav](audio/chinese-long.wav) | `ryan`, `vivian` | About 21 s each |
| `audio/*-stream.wav` | `ryan`, `vivian` | The same four texts, streamed as PCM and saved with a WAV header. The samples are identical to the clips above |
| [vivian-M4.wav](audio/vivian-M4.wav) | `vivian` | Known issue, in the English example sentence: the "3" in "Qwen3-TTS" is missing, and the "4" in "M4" sounds close to the Chinese word for four |
| [vivian-M-four.wav](audio/vivian-M-four.wav) | `vivian` | The same sentence with "M four". The "3" is still missing |
| [vivian-numbers-as-words.wav](audio/vivian-numbers-as-words.wav) | `vivian` | The same sentence with "Qwen three TTS" and "M four" |
| [vivian-4-apples.wav](audio/vivian-4-apples.wav) | `vivian` | Known issue, in "I bought 4 apples and 3 pears." |
| [vivian-four-apples.wav](audio/vivian-four-apples.wav), [ryan-4-apples.wav](audio/ryan-4-apples.wav) | `vivian`, `ryan` | For comparison: that sentence with the numbers as words, and the original with `ryan` |
| [ryan-instructions.wav](audio/ryan-instructions.wav) | `ryan` | The English example sentence with `instructions` set to "Speak with great enthusiasm" |
| [audio/concurrent](audio/concurrent) | `ryan`, `vivian` | Four short requests sent at once, three rounds (run 1) |

## Results

| Run | vLLM-Omni | Content |
| --- | --- | --- |
| 1 | `3c25397fae0dad53c8c6fbadc8b569dfaf830af4` (v0.35.0rc1) | Five rounds of the recipe's table, memory samples, concurrent requests |
| 2 | Same, after a server restart | Two rounds, memory samples |
| 3 | `53c3c40b1575b59122ffaa7b645276b4b7ecbf79` (`main`) | Two rounds, memory samples |
| 4 | `3c25397fae0dad53c8c6fbadc8b569dfaf830af4` (v0.35.0rc1) | Five rounds of four streams with every chunk's arrival time |
| 5 | Same, after a server restart | The published scripts, run once |
| 6 | Same, with Homebrew packages such as FFmpeg blocked by [no-homebrew.sb](scripts/no-homebrew.sb) | The recipe's three requests and the `vivian` and `ryan` comparison clips |

- `run1` to `run3` and `run5`: `wall` is the request time in seconds, `audio` the audio length, `first`
  the arrival of the first bytes, and `smooth_start` the earliest playback start without a gap.
- `*-stream-trace.json`: `chunks` lists arrival time and size of each chunk. `audio_underrun_s` and
  `audio_continuity_ok` come from `vllm_omni/benchmarks/audio_continuity.py`, which starts playback
  at the first chunk.
- `*-memory.csv`: physical footprint of the server processes, sampled every 0.5 s. `helpers_mib`
  includes the sampling script itself.
- [transcripts.tsv](results/transcripts.tsv): unedited output of whisper.cpp with `large-v3-turbo` (q5_0).
- [concurrent.txt](results/concurrent.txt): times of the concurrent requests.
- [startup.txt](results/startup.txt): startup and first-request times, the start with an empty model
  cache, and the start without Homebrew packages.
- [install-failures.txt](results/install-failures.txt): the two errors that the recipe's Install
  section warns about.

## Scripts

With the recipe's server running, in the recipe's environment:

```bash
python scripts/bench.py out/bench 5
python scripts/stream_trace.py out/stream 5
python scripts/concurrent_requests.py out/concurrent 3
python scripts/memwatch.py SERVER_PID memory.jsonl
```
