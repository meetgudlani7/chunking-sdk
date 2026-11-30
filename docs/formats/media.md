# Local media transcription

Media support is opt-in and requires FFmpeg, ffprobe, whisper.cpp's `whisper-cli`,
and explicitly downloaded local ggml weights. The adapter forces CPU inference and
never downloads weights. It returns machine-generated transcript text with source
timestamps; visual content, non-speech sound and recognition errors are not covered
by the chunk coverage metric.

The local check used whisper.cpp 1.9.6 and `ggml-tiny.en.bin` from
[the upstream MIT model repository](https://huggingface.co/ggerganov/whisper.cpp),
revision `5359861c739e955e79d9a303bcbc70fb988958b1`. Verify SHA-256
`921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`
before using that specific artifact. Native FFmpeg builds have different license
conditions; inspect the installed build before redistributing it.

```python
from pathlib import Path
from chunkforge import process_isolated
from chunkforge.config.schema import Config, ParserConfig

config = Config(
    parser=ParserConfig(
        enable_media=True,
        whisper_model="models/whisper-tiny-en/ggml-tiny.en.bin",
    )
)
result = process_isolated(
    Path("speech.wav").read_bytes(),
    filename="speech.wav",
    config=config,
)
```

The default maximum request time is 30 seconds. Media over 300 seconds is rejected
rather than truncated, and shorter inputs may also exceed compute/memory limits.
Real CPU transcription was tested on macOS inside the native sandbox. Linux media
inference has not been verified. Conversion must run in native sandbox mode;
process-only mode is rejected.

The optional regression test synthesizes its own phrase using macOS `say`. It
skips explicitly when the native tools or local weights are absent. No user audio
is sent to a hosted provider in this test.
