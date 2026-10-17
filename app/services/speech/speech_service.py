import asyncio
from pathlib import Path
from faster_whisper import WhisperModel
import av

ALLOWED = {".ogg", ".oga", ".opus", ".mp3", ".wav", ".flac", ".m4a", ".aac", ".mp4"}

class SpeechService:
    def __init__(self, settings):
        self.settings = settings
        self.model = None
        self.lock = asyncio.Lock()

    def _load(self):
        self.model = WhisperModel(self.settings.speech_model_size,
            device=self.settings.speech_device, compute_type=self.settings.speech_compute_type)

    async def load(self):
        await asyncio.to_thread(self._load)

    async def transcribe(self, path):
        async with self.lock:
            # Cancellation must not release the model/file while the native thread is running.
            task = asyncio.create_task(asyncio.to_thread(self._transcribe_sync, Path(path)))
            try:
                return await asyncio.shield(task)
            except asyncio.CancelledError:
                try:
                    await task
                finally:
                    raise

    def _transcribe_sync(self, path):
        if not path.is_file() or path.suffix.lower() not in ALLOWED:
            raise ValueError("Неподдерживаемый аудиофайл")
        # Verify actual decoded length, not only Telegram metadata/container header.
        with av.open(str(path)) as container:
            seconds = 0.0
            for frame in container.decode(audio=0):
                seconds += frame.samples / frame.sample_rate
                if seconds > self.settings.max_audio_seconds:
                    raise ValueError("Аудио превышает лимит длительности")
        if self.model is None:
            self._load()
        segments, _ = self.model.transcribe(str(path), language="ru", beam_size=5,
            vad_filter=True, vad_parameters={"min_silence_duration_ms": 500},
            condition_on_previous_text=False)
        return "\n".join(s.text.strip() for s in segments if s.text.strip()).strip()
