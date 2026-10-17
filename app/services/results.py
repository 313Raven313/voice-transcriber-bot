from collections import OrderedDict
from dataclasses import dataclass
from time import monotonic
from uuid import uuid4
from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup

@dataclass
class Result:
    owner: int
    chat: int
    text: str
    created: float

class ResultStore:
    def __init__(self, ttl=3600, capacity=100):
        self.ttl, self.capacity = ttl, capacity
        self.items = OrderedDict()
    def purge(self):
        now = monotonic()
        for key in list(self.items):
            if now - self.items[key].created >= self.ttl:
                del self.items[key]
    def add(self, owner, chat, text):
        self.purge()
        while len(self.items) >= self.capacity:
            self.items.popitem(last=False)
        key = uuid4().hex[:16]
        self.items[key] = Result(owner, chat, text, monotonic())
        return key
    def get(self, key, owner, chat):
        self.purge()
        item = self.items.get(key)
        return item if item and item.owner == owner and item.chat == chat else None

def keyboard(key):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=label, callback_data=f"text:{key}:{mode}")]
        for label, mode in [("Исправить текст", "correct"), ("Структурировать", "structure"),
                            ("Краткое содержание", "summary"), ("Исходный текст", "raw")]
    ])

async def send_text(message, text, markup=None):
    # Conservative bound also covers astral characters counted as UTF-16 pairs.
    if len(text.encode('utf-16-le')) // 2 <= 3900:
        await message.answer(text, parse_mode=None, reply_markup=markup)
    else:
        await message.answer_document(BufferedInputFile(text.encode('utf-8'), filename='transcription.txt'),
            caption="Текст целиком — в файле.", reply_markup=markup)
