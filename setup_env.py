from getpass import getpass
from pathlib import Path
from dotenv import dotenv_values, set_key
from aiogram.utils.token import validate_token

def main():
    env = Path(__file__).resolve().parent / '.env'
    values = dotenv_values(env)
    if not values.get('BOT_TOKEN'):
        source = input('Path to old project folder (Enter to enter token): ').strip().strip('"')
        old = Path(source) / '.env' if source else None
        if old and old.is_file() and old.resolve() != env.resolve():
            # Whitelisted configuration only. The original .env remains untouched.
            previous = dotenv_values(old)
            if not previous.get('GEMINI_API_KEY') and previous.get('GOOGLE_API_KEY'):
                previous['GEMINI_API_KEY'] = previous['GOOGLE_API_KEY']
            for key in dotenv_values(env):
                if previous.get(key) is not None:
                    set_key(env, key, previous[key])
            values = dotenv_values(env)
        token = values.get('BOT_TOKEN') or getpass('Telegram BOT_TOKEN (hidden): ')
        validate_token(token)
        set_key(env, 'BOT_TOKEN', token)
    if not dotenv_values(env).get('GEMINI_API_KEY'):
        key = getpass('Gemini API key (Enter to skip AI): ')
        if key:
            set_key(env, 'GEMINI_API_KEY', key)
    validate_token(dotenv_values(env).get('BOT_TOKEN', ''))

if __name__ == '__main__':
    main()
