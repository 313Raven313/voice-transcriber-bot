from pathlib import Path


class SpeechService:
    
    def __init__(self):
        pass
    
    def load_model(self):
            pass
    
    def validate_file(
            self,
            path:Path
        ):
            pass
    
    async def transcribe(
        self,
        path: Path,
    ) -> str:
        raise NotImplementedError
    
    
    
    
    