# BackgroundRemoverPro (Telegram Bot)

এটি একটি Python Telegram Bot। ব্যবহারকারী ছবি পাঠালে remove.bg API দিয়ে ব্যাকগ্রাউন্ড সরিয়ে Transparent PNG ফেরত দেয়।

## ফাইল
- `bot.py` — বট ও ছবি প্রসেসিং
- `requirements.txt` — Python dependencies
- `Procfile` — Railway worker start command
- `runtime.txt` — Python runtime
- `.env.example` — প্রয়োজনীয় environment variable-এর নমুনা

## প্রয়োজন
1. Telegram BotFather থেকে Bot Token
2. remove.bg থেকে API Key
3. Railway account

## Railway-তে deploy
1. এই প্রজেক্ট GitHub repository-তে upload করুন।
2. আসল `.env` ফাইল আপলোড করবেন না। `.gitignore` সেটি বাদ রাখে।
3. Railway-তে New Project → Deploy from GitHub Repo নির্বাচন করুন।
4. Railway Variables-এ যোগ করুন:
   - `BOT_TOKEN` = BotFather-এর token
   - `REMOVE_BG_API_KEY` = remove.bg API key
5. Railway service-এর Settings-এ Start Command `python bot.py` দিন, অথবা Procfile worker process ব্যবহার করুন।
6. Deploy করুন এবং Logs-এ `Background Remover Pro bot is starting...` দেখুন।
7. Telegram-এ নিজের বট খুলে `/start` পাঠিয়ে ছবি দিয়ে পরীক্ষা করুন।

## গুরুত্বপূর্ণ
- Railway-তে bot-টি **Worker** হিসেবে চালাবেন; public domain বা HTTP port দরকার নেই।
- একই Bot Token দিয়ে এক সময়ে একটিই polling instance চালু রাখুন।
- remove.bg API ব্যবহারে credit/plan অনুযায়ী খরচ বা সীমা থাকতে পারে।
- API Key বা Bot Token কারও সঙ্গে শেয়ার করবেন না এবং GitHub-এ দেবেন না।
- এই বট ছবি Railway memory-তে অস্থায়ীভাবে ধরে, স্থায়ীভাবে সংরক্ষণ করে না।
- Telegram-এর file size এবং remove.bg-এর বর্তমান API limit প্রযোজ্য।
