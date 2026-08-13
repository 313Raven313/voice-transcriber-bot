import logging
import asyncio

from pathlib import Path
from faster_whisper import WhisperModel
from app.utils.config import get_settings


logger = logging.getLogger(__name__)


class SpeechService:
    
    def __init__(self):
        settings = get_settings()
        
        self.model = WhisperModel(
            settings.speech_model_size,
            device=settings.speech_device,
            compute_type=settings.speech_compute_type,
        )
        
        logger.info("Модель успешно загружена")
    
    def validate_file(
            self,
            path:Path
        ) -> None:

            allowed_audio = {
                ".mp3",
                ".wav",
                ".ogg",
                ".flac",
                ".m4a"
            }
        
            if not path.exists():
                raise FileNotFoundError(
                    f"Файл не найден: {path}"
                )
            
            if not path.is_file():
                raise IsADirectoryError(
                    f"По указанному пути находится не файл: {path}"
                )
            
            if path.suffix.lower() not in allowed_audio:
                raise ValueError(
                    f"Неподдреживаемый формат файла: {path.suffix}. "
                    f"Допустимые форматы: {', '.join(allowed_audio)}"
                )
    
    async def transcribe(
        self,
        path: Path,
    ) -> str:
        
        self.validate_file(path)
     
        text = await asyncio.to_thread(
            self._transcribe_sync,
            path,
        )
                    
        return text
    
    def _transcribe_sync(
        self,
        path: Path,
    ) -> str:
        
        segments, info = self.model.transcribe(
            str(path),
            language = "ru",
            beam_size=5,
            vad_filter=True,
            vad_parameters={
                "min_silence_duration_ms": 500,
            },
            condition_on_previous_text=False,
        )
        
        logger.info(
            "Определен язык: %s (%.2f)",
            info.language,
            info.language_probability,
        )
        
        text = "\n".join(
            segment.text.strip()
            for segment in segments
        )
        
        return text