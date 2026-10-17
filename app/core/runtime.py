import asyncio
from app.services.results import ResultStore
from app.services.ai import AIService
from app.services.speech.speech_service import SpeechService

class Runtime:
    def __init__(self, settings):
        self.settings = settings
        self.speech = SpeechService(settings)
        self.ai = AIService(settings)
        self.results = ResultStore()
        self.busy = set()
        self.pending = 0
        self.ai_busy = set()
    def admit(self, user):
        if user in self.busy or self.pending >= self.settings.max_pending:
            return False
        self.busy.add(user)
        self.pending += 1
        return True
    def release(self, user):
        self.busy.discard(user)
        self.pending -= 1
