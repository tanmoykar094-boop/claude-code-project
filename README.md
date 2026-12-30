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

## প্রোমো রিল (২৬ সেকেন্ড)

ভিডিও: [`output/gyanirman_promo_newvoice.mp4`](output/gyanirman_promo_newvoice.mp4)

- `promo/script.txt`: ভয়েসওভারের স্ক্রিপ্ট
- `promo/voice/narration.wav`: ভয়েসওভার (প্রতিটি লাইনের সময় `render_promo.py`-তে)
- `promo/render_promo.py`: ফ্রেম, সাবটাইটেল ও মিউজিক তৈরি করে

```bash
python promo/render_promo.py output/gyanirman_promo_newvoice.mp4
```

আবার রেন্ডার করতে তিনটি ক্লিপ `promo/footage/`-এ রাখতে হবে (রিপোতে নেই): `study.mp4`, `confused.mp4`, `world.mp4`। গুগল ড্রাইভের Gyanirman ফোল্ডারে এগুলোর নাম যথাক্রমে `FlowMusic_video_Video.mp4`, `361716259_1796206406394726.mp4`, `gyanirman_course_world_9x16.mp4`।

## ১০টা স্কিল রিল (16:9)

ভিডিও: [`output/gyanirman_10_skills.mp4`](output/gyanirman_10_skills.mp4)। কোড `skills/render_skills.py`, কম্পিউটারে তৈরি ভয়েস `skills/voice/`।

```bash
python skills/render_skills.py output/gyanirman_10_skills.mp4
```

## সুতো-স্টাইল বিজ্ঞাপন রিল (9:16)

ভিডিও: [`output/gyanirman_thread_ad.mp4`](output/gyanirman_thread_ad.mp4)

```bash
python ad/render_thread.py output/gyanirman_thread_ad.mp4 --fb "Tanmoy learn & earn"
```

`promo/footage/world.mp4` লাগবে। মিউজিক কোড থেকেই তৈরি হয়।

## কোর্স পরিচিতি রিল (২D বই-চরিত্র)

ভিডিও: [`output/gyanirman_courses.mp4`](output/gyanirman_courses.mp4)

```bash
python courses/render_courses.py output/gyanirman_courses.mp4 --wa "+91 XXXXX XXXXX"   # অফার বাদ দিতে --no-offer
```
