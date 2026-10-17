param([string]$ProjectPath = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path (Join-Path $ProjectPath 'run.py'))) {
    $ProjectPath = (Read-Host 'Enter project folder containing run.py').Trim('"')
}
$python = Join-Path $ProjectPath '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = Join-Path $ProjectPath 'venv\Scripts\python.exe' }
if (-not (Test-Path $python)) { throw 'Project Python environment not found.' }
$code = @'
import asyncio
import os
import sys
from urllib.request import getproxies
sys.path.insert(0, sys.argv[1])
import httpx
from app.utils.config import get_settings

async def main():
    settings = get_settings()
    key = settings.gemini_api_key.get_secret_value()
    model = settings.gemini_model
    secrets = [key, settings.bot_token.get_secret_value()]
    def safe(value):
        text = str(value)
        for secret in secrets:
            if secret:
                text = text.replace(secret, '[REDACTED]')
        return text[:3000]
    print('Model:', safe(model))
    print('Gemini key configured:', bool(key))
    print('Python proxy configured:', bool(getproxies()))
    if not key:
        print('GEMINI_API_KEY is missing in project settings.')
        return
    try:
        async with httpx.AsyncClient(timeout=40) as client:
            response = await client.post(
                f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                headers={'x-goog-api-key': key},
                json={'contents': [{'role': 'user', 'parts': [{'text': 'Reply with OK.'}]}],
                      'generationConfig': {'maxOutputTokens': 1024}},
            )
        print('HTTP status:', response.status_code)
        try:
            payload = response.json()
        except ValueError:
            print('Response is not JSON. Check proxy or network filtering.')
            return
        error = payload.get('error')
        if isinstance(error, dict):
            print('Google status:', safe(error.get('status', '')))
            print('Google message:', safe(error.get('message', '')))
            for detail in error.get('details', []):
                if isinstance(detail, dict) and detail.get('reason'):
                    print('Reason:', safe(detail['reason']))
        elif response.is_success:
            candidates = payload.get('candidates', [])
            print('Connection accepted by Google.')
            print('Finish reason:', safe(candidates[0].get('finishReason', '') if candidates else 'no candidate'))
        else:
            print('Unexpected error response format.')
    except httpx.RequestError as exc:
        print('Network exception:', type(exc).__name__)
        print('Message:', safe(exc))

asyncio.run(main())
'@
$temp = [System.IO.Path]::GetTempFileName()
$encoding = New-Object System.Text.UTF8Encoding($false)
try {
    [System.IO.File]::WriteAllText($temp, $code, $encoding)
    & $python $temp $ProjectPath
    if ($LASTEXITCODE -ne 0) { throw 'Diagnostic failed. Send the terminal output.' }
} finally {
    if (Test-Path $temp) { Remove-Item -LiteralPath $temp }
}
