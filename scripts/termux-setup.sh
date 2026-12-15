#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

echo "تهيئة بوت Site Stress Tester على Android..."
pkg update -y
pkg install -y python git

PROJECT="$HOME/site-stress-tester"
if [ -d "$PROJECT/.git" ]; then
  git -C "$PROJECT" pull --ff-only
else
  git clone https://github.com/saberbensaid2023-cmyk/site-stress-tester.git "$PROJECT"
fi
cd "$PROJECT"

python -m pip install --upgrade pip
python -m pip install -r requirements-android.txt

if [ -z "${TELEGRAM_BOT_TOKEN:-}" ]; then
  printf "ألصق رمز البوت من BotFather ثم اضغط Enter: "
  read -r -s TELEGRAM_BOT_TOKEN
  printf "\n"
fi

if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
  echo "لم يتم إدخال رمز البوت. لم يتم تشغيله."
  exit 1
fi

export TELEGRAM_BOT_TOKEN
python - <<'PY'
import os
import httpx
token = os.environ["TELEGRAM_BOT_TOKEN"].strip()
try:
    response = httpx.get(f"https://api.telegram.org/bot{token}/getMe", timeout=15)
    data = response.json()
except Exception as exc:
    raise SystemExit(f"تعذر الاتصال بـ Telegram: {exc}")
if not data.get("ok"):
    raise SystemExit("رمز البوت غير صالح. لم يتم حفظه.")
print("تم التحقق من رمز Telegram.")
PY

umask 077
printf 'TELEGRAM_BOT_TOKEN=%s\nDATABASE_PATH=./data/jobs.sqlite3\n' "$TELEGRAM_BOT_TOKEN" > .env
unset TELEGRAM_BOT_TOKEN

echo "تم الإعداد. سيبدأ البوت الآن. لإيقافه اضغط Ctrl+C."
python -m app.polling
