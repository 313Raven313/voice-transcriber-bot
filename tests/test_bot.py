import asyncio, tempfile, unittest, wave
import httpx
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch
from aiogram.types import Message
from app.utils.config import Settings
from app.services.results import ResultStore, send_text
from app.services.ai import AIService, AIProcessMode
from app.services.file_service import download_file, MAX_BYTES
from app.services.speech.speech_service import SpeechService
from app.core.runtime import Runtime
from app.handlers.voice import voice_handler, process_text

def settings(**kw):
 kw.setdefault('gemini_api_key','fake-test-key');return Settings(_env_file=None,bot_token='123456:FAKE_TOKEN_FOR_TESTS_ONLY',**kw)
def message():
 m=Mock(spec=Message);m.chat=NS(id=12,type='private');m.from_user=NS(id=1)
 m.voice=NS(file_id='v',duration=3,file_size=100);m.audio=m.document=None
 m.answer=AsyncMock();m.answer_document=AsyncMock();return m

class StoreTests(unittest.TestCase):
 def test_isolation(self):
  s=ResultStore();k=s.add(1,2,'x');self.assertIsNotNone(s.get(k,1,2));self.assertIsNone(s.get(k,2,2));self.assertIsNone(s.get(k,1,3))
 def test_expiry(self):
  s=ResultStore(ttl=1)
  with patch('app.services.results.monotonic',return_value=10):k=s.add(1,2,'x')
  with patch('app.services.results.monotonic',return_value=12):self.assertIsNone(s.get(k,1,2))
 def test_capacity(self):
  s=ResultStore(capacity=1);k=s.add(1,2,'x');s.add(1,2,'y');self.assertIsNone(s.get(k,1,2))
 def test_admission(self):
  r=Runtime(settings(max_pending=1));self.assertTrue(r.admit(1));self.assertFalse(r.admit(1));self.assertFalse(r.admit(2));r.release(1);self.assertTrue(r.admit(2))
 def test_url_encoding(self):self.assertIn('a%40b%3A%2F%25',settings(db_password='a@b:/%').database_url)

class AsyncTests(unittest.IsolatedAsyncioTestCase):
 async def test_long_unicode(self):
  m=message();await send_text(m,'😀'*2100);m.answer_document.assert_awaited_once();m.answer.assert_not_awaited()
 async def test_html_plain(self):
  m=message();await send_text(m,'<tag> &');self.assertIsNone(m.answer.await_args.kwargs['parse_mode'])
 async def test_ai_modes(self):
  c=NS(post=AsyncMock(return_value=httpx.Response(200,json={'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'result'}]}}]})));a=AIService(settings(),c)
  for mode in (AIProcessMode.CORRECT,AIProcessMode.STRUCTURE,AIProcessMode.SUMMARY):self.assertEqual(await a.process('x',mode),'result')
  self.assertEqual(c.post.await_count,3);self.assertEqual(c.post.await_args.kwargs['headers']['x-goog-api-key'],'fake-test-key');self.assertNotIn('key=',c.post.await_args.args[0])
 async def test_raw_no_api(self):self.assertEqual(await AIService(settings()).process('x',AIProcessMode.RAW),'x')
 async def test_missing_key(self):
  with self.assertRaises(RuntimeError):await AIService(settings(gemini_api_key='')).process('x',AIProcessMode.CORRECT)
 async def test_incomplete(self):
  c=NS(post=AsyncMock(return_value=httpx.Response(200,json={'candidates':[{'finishReason':'MAX_TOKENS','content':{'parts':[{'text':'partial'}]}}]})))
  with self.assertRaises(RuntimeError):await AIService(settings(),c).process('x',AIProcessMode.CORRECT)
 async def test_empty_ai(self):
  c=NS(post=AsyncMock(return_value=httpx.Response(200,json={'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':' '}]}}]})))
  with self.assertRaises(RuntimeError):await AIService(settings(),c).process('x',AIProcessMode.CORRECT)
 async def test_partial_download(self):
  with tempfile.TemporaryDirectory() as d:
   async def fail(*a,**kw):Path(kw['destination']).write_bytes(b'partial');raise OSError()
   b=NS(get_file=AsyncMock(return_value=NS(file_path='f',file_size=100)),download_file=fail)
   with patch('app.services.file_service.TEMP_DIR',Path(d)):
    with self.assertRaises(OSError):await download_file(b,'x','ogg')
   self.assertFalse(list(Path(d).iterdir()))
 async def test_oversize(self):
  b=NS(get_file=AsyncMock(return_value=NS(file_path='f',file_size=MAX_BYTES+1)),download_file=AsyncMock())
  with self.assertRaises(ValueError):await download_file(b,'x','ogg')
  b.download_file.assert_not_awaited()
 async def test_pipeline_success(self):
  r=Runtime(settings());r.speech.transcribe=AsyncMock(return_value='raw');m=message()
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'x.ogg';f.write_bytes(b'x')
   with patch('app.handlers.voice.download_file',AsyncMock(return_value=f)):await voice_handler(m,Mock(),r)
   self.assertFalse(f.exists());self.assertEqual(r.pending,0);self.assertEqual(next(iter(r.results.items.values())).text,'raw')
 async def test_download_failure(self):
  r=Runtime(settings())
  with patch('app.handlers.voice.download_file',AsyncMock(side_effect=OSError())):await voice_handler(message(),Mock(),r)
  self.assertEqual(r.pending,0);self.assertFalse(r.busy)
 async def test_no_speech(self):
  r=Runtime(settings());r.speech.transcribe=AsyncMock(return_value='');m=message()
  with patch('app.handlers.voice.download_file',AsyncMock(return_value=Path('/nonexistent'))):await voice_handler(m,Mock(),r)
  self.assertFalse(r.results.items);self.assertIn('Речь не обнаружена',m.answer.await_args.args[0])
 async def test_ai_failure_keeps_raw(self):
  r=Runtime(settings());k=r.results.add(1,12,'raw');r.ai.process=AsyncMock(side_effect=RuntimeError())
  c=NS(message=message(),from_user=NS(id=1),data=f'text:{k}:correct',answer=AsyncMock());await process_text(c,r)
  self.assertEqual(r.results.get(k,1,12).text,'raw');self.assertFalse(r.ai_busy)
 async def test_other_user_callback(self):
  r=Runtime(settings());k=r.results.add(1,12,'raw');r.ai.process=AsyncMock()
  await process_text(NS(message=message(),from_user=NS(id=2),data=f'text:{k}:correct',answer=AsyncMock()),r);r.ai.process.assert_not_awaited()
 async def test_allowlist(self):
  r=Runtime(settings(allowed_user_ids='2'))
  with patch('app.handlers.voice.download_file',AsyncMock()) as dl:await voice_handler(message(),Mock(),r);dl.assert_not_awaited()
 async def test_actual_duration(self):
  s=SpeechService(settings(max_audio_seconds=1))
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'long.wav'
   with wave.open(str(p),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(b'\x00\x00'*32000)
   with self.assertRaises(ValueError):await s.transcribe(p)
 async def test_serialization(self):
  import time
  s=SpeechService(settings());active=0;peak=0
  def transcribe(p):
   nonlocal active,peak
   active+=1;peak=max(peak,active);time.sleep(.01);active-=1;return 'ok'
  s._transcribe_sync=transcribe
  await asyncio.gather(s.transcribe('a'),s.transcribe('b'));self.assertEqual(peak,1)
 async def test_cancel_holds_lock(self):
  import threading
  started=threading.Event();finished=threading.Event();s=SpeechService(settings())
  def transcribe(p):started.set();finished.wait(timeout=2);return 'ok'
  s._transcribe_sync=transcribe;t=asyncio.create_task(s.transcribe('a'));await asyncio.to_thread(started.wait,1);t.cancel();await asyncio.sleep(.01)
  self.assertTrue(s.lock.locked());finished.set()
  with self.assertRaises(asyncio.CancelledError):await t
  self.assertFalse(s.lock.locked())

 async def test_rate_limit_cooldown(self):
  c=NS(post=AsyncMock(return_value=httpx.Response(429)));a=AIService(settings(),c)
  for _ in range(2):
   with self.assertRaises(RuntimeError):await a.process('x',AIProcessMode.CORRECT)
  self.assertEqual(c.post.await_count,1)
 async def test_region_error(self):
  c=NS(post=AsyncMock(return_value=httpx.Response(400)))
  with self.assertRaisesRegex(RuntimeError,'регион'):await AIService(settings(),c).process('x',AIProcessMode.CORRECT)
 async def test_network_error(self):
  c=NS(post=AsyncMock(side_effect=httpx.ConnectError('secret-detail')))
  with self.assertRaisesRegex(RuntimeError,'сеть'):await AIService(settings(),c).process('x',AIProcessMode.CORRECT)
 async def test_thoughts_excluded(self):
  c=NS(post=AsyncMock(return_value=httpx.Response(200,json={'candidates':[{'finishReason':'STOP','content':{'parts':[{'thought':True,'text':'hidden'},{'text':'visible'}]}}]})))
  self.assertEqual(await AIService(settings(),c).process('x',AIProcessMode.CORRECT),'visible')
