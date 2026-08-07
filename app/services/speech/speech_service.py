import logging

from pathlib import Path
from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)


class SpeechService:
    
    def __init__(
        self,
        model_size: str="base",
        device: str="cpu",
        compute_type: str="int8"
    ):
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
        )
        
        logger.info("Модель успешно загружена")
    
    def validate_file(
            self,
            path:Path
        ):
            pass
    
    async def transcribe(
        self,
        path: Path,
    ) -> str:
        
        self.validate_file(path)
        
        segments, info = self.model.transcribe(
            str(path),
            language="ru",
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