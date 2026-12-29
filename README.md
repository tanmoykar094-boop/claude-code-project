# claude-code-project

জ্ঞাননির্মাণ (Gyanirman) ইন্ট্রো রিল: 1080×1920, 30fps, ৩০ সেকেন্ডের মোশন গ্রাফিক ভিডিও।

তৈরি ভিডিও: [`output/gyanirman_intro_reel.mp4`](output/gyanirman_intro_reel.mp4)

## ফাইল

| ফাইল | কাজ |
|---|---|
| `render.py` | সব ফ্রেম আঁকে এবং ভিডিও বানায় |
| `cut_person.py` | ছবি থেকে ব্যাকগ্রাউন্ড সরিয়ে `assets/person.png` বানায় |
| `fetch_fonts.sh` | দরকারি ফন্ট `fonts/` ফোল্ডারে নামায় |
| `assets/` | উপস্থাপকের কাট-আউট ছবি ও লোগো |

## আবার রেন্ডার করা

দরকার: Python 3, FFmpeg, FreeSerif ফন্ট (`fonts-freefont-ttf`), Pillow-এর RAQM সাপোর্ট (বাংলা যুক্তাক্ষরের জন্য)।

```bash
pip install -r requirements.txt
./fetch_fonts.sh
python render.py reference.mp4 output/gyanirman_intro_reel.mp4
```

`reference.mp4` রিপোতে নেই। এটি অন্য নির্মাতার রিল, যার অডিও হুবহু কপি হয়। নিজের কাছে থাকা ফাইলটি দিন।

কয়েকটি ফ্রেম দেখতে: `python render.py reference.mp4 stills 50,120,748` (ফল `stills.png`)।

## অধিকার

ছবি ও লোগো জ্ঞাননির্মাণের। ভিডিওর অডিও রেফারেন্স রিল থেকে নেওয়া, এর স্বত্ব এই প্রজেক্টের নয়।
