

import os
import csv
import json
import time
import sys
import threading
import webbrowser
from datetime import datetime
from typing import List, Dict

try:
    from scrapers import scrape_google_maps, scrape_bama
except ImportError:
    print("خطا: ابتدا pip install -r requirements.txt را اجرا کنید")
    sys.exit(1)

CATEGORIES = [
    "نمایشگاه خودرو",
    "مشاور املاک",
    "تعمیرگاه خودرو",
    "رستوران",
    "فروشگاه لوازم خانگی",
    "پزشک و کلینیک",
    "آموزشگاه",
    "سالن زیبایی",
    "داروخانه",
    "هتل و اقامتگاه",
    "بانک و صرافی",
    "سوپرمارکت",
]

PROVINCES = {
    "تهران": {
        "cities": ["تهران", "کرج", "ورامین", "شهریار", "اسلامشهر", "ری", "فردیس", "نظرآباد", "هشتگرد", "رباط کریم", "پاکدشت", "قرچک", "بومهن", "دماوند", "فیروزکوه", "قدس", "ملارد", "پیشوا", "لواسان", "شمیرانات", "آبسرد", "باقرشهر", "کهریزک", "فردوسیه"],
        "lat": 35.6892, "lng": 51.3890
    },
    "خراسان رضوی": {
        "cities": ["مشهد", "نیشابور", "سبزوار", "تربت حیدریه", "قوچان", "کاشمر", "تربت جام", "گناباد", "درگز", "تایباد", "خواف", "بردسکن", "چناران", "فریمان", "رشتخوار", "کلات", "داورزن", "مه‌ولات", "جغتای", "باخرز", "خلیل‌آباد", "زاوه"],
        "lat": 36.2605, "lng": 59.6168
    },
    "اصفهان": {
        "cities": ["اصفهان", "کاشان", "نجف‌آباد", "شاهین‌شهر", "خمینی‌شهر", "مبارکه", "لنجان", "فلاورجان", "شهرضا", "گلپایگان", "اردستان", "نطنز", "سمیرم", "خوانسار", "فریدونشهر", "آران و بیدگل", "برخوار", "تیران", "چادگان", "دهاقان", "زرین‌شهر", "نائین", "مورچه‌خورت"],
        "lat": 32.6539, "lng": 51.6660
    },
    "فارس": {
        "cities": ["شیراز", "مرودشت", "جهرم", "فسا", "لار", "کازرون", "فیروزآباد", "آباده", "نی‌ریز", "داراب", "استهبان", "اقلید", "ممسنی", "لامرد", "زرین‌دشت", "بوانات", "خرامه", "خنج", "سپیدان", "سروستان", "مهر", "پاسارگاد", "گراش", "کوار", "لارستان", "رستم"],
        "lat": 29.5918, "lng": 52.5836
    },
    "آذربایجان شرقی": {
        "cities": ["تبریز", "مراغه", "مرند", "اهر", "میانه", "بناب", "سراب", "هشترود", "عجب‌شیر", "ملکان", "کلیبر", "شبستر", "هریس", "چاراویماق", "ورزقان", "بستان‌آباد", "جلفا", "آذرشهر", "اسکو", "تسوج", "مامقان"],
        "lat": 38.0962, "lng": 46.2738
    },
    "البرز": {
        "cities": ["کرج", "فردیس", "نظرآباد", "هشتگرد", "ماهدشت", "محمدشهر", "گرمدره", "شهریار", "ساوجبلاغ", "چهارباغ", "اشتهارد", "طالقان", "کمال‌شهر", "مشکین‌دشت", "حصارک", "آسارا"],
        "lat": 35.8400, "lng": 50.9391
    },
    "خوزستان": {
        "cities": ["اهواز", "آبادان", "خرمشهر", "دزفول", "بهبهان", "شوش", "اندیمشک", "ماهشهر", "مسجدسلیمان", "ایذه", "شادگان", "رامهرمز", "هفتکل", "لالی", "امیدیه", "باغ‌ملک", "حمیدیه", "رامشیر", "شوشتر", "گتوند", "هندیجان", "هویزه", "سوسنگرد"],
        "lat": 31.3183, "lng": 48.6706
    },
    "قم": {
        "cities": ["قم", "جعفریه", "دستجرد", "خلجستان", "سلفچگان", "کهک", "قنوات"],
        "lat": 34.6401, "lng": 50.8764
    },
    "گیلان": {
        "cities": ["رشت", "انزلی", "لاهیجان", "لنگرود", "صومعه‌سرا", "آستارا", "تالش", "رودبار", "فومن", "ماسال", "رضوانشهر", "شفت", "آستانه اشرفیه", "رودسر", "سیاهکل", "هشتپر", "کلاچای", "خمام", "سنگر"],
        "lat": 37.2809, "lng": 49.5832
    },
    "مازندران": {
        "cities": ["ساری", "آمل", "بابل", "قائمشهر", "نوشهر", "چالوس", "بابلسر", "تنکابن", "رامسر", "بهشهر", "نکا", "ساوادکوه", "جویبار", "محمودآباد", "سرخرود", "امیرکلا", "زیرآب", "سلمان‌شهر", "شیرگاه", "عباس‌آباد", "گلوگاه", "کلاردشت", "نور"],
        "lat": 36.5657, "lng": 53.0585
    },
    "کرمانشاه": {
        "cities": ["کرمانشاه", "اسلام‌آباد غرب", "سنقر", "جوانرود", "کنگاور", "صحنه", "هرسین", "پاوه", "ثلاث باباجانی", "روانسر", "گیلانغرب", "دالاهو", "قصرشیرین", "سرپل ذهاب"],
        "lat": 34.3142, "lng": 47.0650
    },
    "همدان": {
        "cities": ["همدان", "ملایر", "نهاوند", "اسدآباد", "تویسرکان", "بهار", "رزن", "کبودراهنگ", "فامنین", "لالجین"],
        "lat": 34.7990, "lng": 48.5146
    },
    "یزد": {
        "cities": ["یزد", "میبد", "اردکان", "بافق", "تفت", "مهریز", "ابرکوه", "صدوق", "خاتم", "اشکذر", "بهاباد", "مروست", "هرات", "ندوشن"],
        "lat": 31.8974, "lng": 54.3569
    },
    "کرمان": {
        "cities": ["کرمان", "جیرفت", "سیرجان", "رفسنجان", "بم", "زرند", "شهربابک", "عنبرآباد", "کهنوج", "بردسیر", "انار", "ریگان", "منوجان", "قلعه‌گنج", "فاریاب", "ارزوئیه", "رابر", "نرماشیر", "بافت", "راور", "کوهبنان"],
        "lat": 30.2839, "lng": 57.0834
    },
    "آذربایجان غربی": {
        "cities": ["ارومیه", "خوی", "مهاباد", "بوکان", "میاندوآب", "سلماس", "اشنویه", "پیرانشهر", "نقده", "شاهین‌دژ", "سردشت", "تکاب", "ماکو", "چالدران", "پلدشت", "شوط"],
        "lat": 37.5527, "lng": 45.0760
    },
    "سیستان و بلوچستان": {
        "cities": ["زاهدان", "چابهار", "زابل", "ایرانشهر", "خاش", "نیکشهر", "سراوان", "زهک", "هیرمند", "دلگان", "سرباز", "بمپور", "میرجاوه", "فنوج", "کنارک", "قصرقند", "لاشار"],
        "lat": 29.4963, "lng": 60.8629
    },
    "هرمزگان": {
        "cities": ["بندرعباس", "بندرلنگه", "قشم", "میناب", "حاجی‌آباد", "جاسک", "خمیر", "بشاگرد", "ابوموسی", "پارسیان", "سیریک", "رودان", "گاوبندی", "کیش", "بستک", "دهبارز", "گوهران"],
        "lat": 27.1865, "lng": 56.2808
    },
    "اردبیل": {
        "cities": ["اردبیل", "پارس‌آباد", "خلخال", "مشگین‌شهر", "گرمی", "نمین", "نیر", "کوثر", "بیله‌سوار", "هیر", "اصلاندوز", "گیوی", "سرعین", "هشتجین"],
        "lat": 38.2498, "lng": 48.2933
    },
    "بوشهر": {
        "cities": ["بوشهر", "گناوه", "برازجان", "دیر", "تنگستان", "کنگان", "عسلویه", "جم", "دیلم", "دشتی", "دشتستان", "چغادک"],
        "lat": 28.9688, "lng": 50.8385
    },
    "کردستان": {
        "cities": ["سنندج", "سقز", "بانه", "قروه", "مریوان", "کامیاران", "دیواندره", "بیجار", "دهگلان", "سروآباد"],
        "lat": 35.3219, "lng": 46.9861
    },
    "لرستان": {
        "cities": ["خرم‌آباد", "بروجرد", "الیگودرز", "کوهدشت", "دورود", "ازنا", "پلدختر", "نورآباد", "دلفان", "رومشکان", "سلسله", "الشتر"],
        "lat": 33.4878, "lng": 48.3558
    },
    "قزوین": {
        "cities": ["قزوین", "تاکستان", "آبیک", "بوئین‌زهرا", "آوج", "الوند", "شال", "محمدیه", "اقبالیه", "رازمیان", "سگزآباد"],
        "lat": 36.2688, "lng": 50.0041
    },
    "گلستان": {
        "cities": ["گرگان", "گنبد کاووس", "علی‌آباد کتول", "بندر گز", "کردکوی", "بندر ترکمن", "آق‌قلا", "مینودشت", "رامیان", "آزادشهر", "کلاله", "مراوه‌تپه", "گالیکش", "نوکنده"],
        "lat": 36.8428, "lng": 54.4355
    },
    "سمنان": {
        "cities": ["سمنان", "شاهرود", "دامغان", "گرمسار", "ایوانکی", "آرادان", "بسطام", "میامی", "سرخه", "شهمیرزاد"],
        "lat": 35.5729, "lng": 53.3975
    },
    "چهارمحال و بختیاری": {
        "cities": ["شهرکرد", "بروجن", "فارسان", "لردگان", "اردل", "سامان", "کیار", "کوهرنگ", "بن", "هفشجان", "جونقان"],
        "lat": 32.3256, "lng": 50.8644
    },
    "خراسان جنوبی": {
        "cities": ["بیرجند", "قاین", "فردوس", "طبس", "نهبندان", "بشرویه", "سربیشه", "درمیان", "زیرکوه", "سرایان", "خوسف"],
        "lat": 32.8663, "lng": 59.2211
    },
    "ایلام": {
        "cities": ["ایلام", "مهران", "دهلران", "آبدانان", "ایوان", "دره‌شهر", "ملکشاهی", "چرداول", "بدره", "موسیان", "سرابله", "شیروان و چرداول"],
        "lat": 33.6374, "lng": 46.4227
    },
    "زنجان": {
        "cities": ["زنجان", "ابهر", "خرمدره", "قیدار", "هیدج", "ماهنشان", "سلطانیه", "آب‌بر", "دندی", "ایجرود", "طارم", "چورزق"],
        "lat": 36.6736, "lng": 48.4787
    },
    "مرکزی": {
        "cities": ["اراک", "ساوه", "خمین", "محلات", "شازند", "آشتیان", "تفرش", "دلیجان", "زرندیه", "خنداب", "کمیجان", "فرمهین", "میلاجرد", "نوبران"],
        "lat": 34.0954, "lng": 49.7013
    },
    "خراسان شمالی": {
        "cities": ["بجنورد", "شیروان", "اسفراین", "مانه و سملقان", "جاجرم", "گرمه", "فاروج", "رازوجرگلان", "آشخانه", "صفی‌آباد", "درق"],
        "lat": 37.4748, "lng": 57.3290
    },
    "کهگیلویه و بویراحمد": {
        "cities": ["یاسوج", "گچساران", "دهدشت", "چرام", "دنا", "باشت", "لنده", "سی‌سخت", "بهمئی", "لیکک", "مارگون"],
        "lat": 30.6682, "lng": 51.5879
    },
}

BAMA_PROVINCES = {
    "زنجان": ["زنجان", "خرمدره", "ابهر", "خدابنده", "ماه‌نشان", "طارم", "قیدار", "هیدج", "سلطانیه", "آب‌بر", "ایجرود"],
    "تهران": ["تهران", "شهریار", "اسلامشهر", "شمیرانات", "ری", "رباط کریم", "قدس", "رودهن", "ورامین", "پاکدشت", "ملارد", "دماوند", "لواسان", "پیشوا", "فیروزکوه"],
    "البرز": ["کرج", "هشتگرد", "نظرآباد", "ساوجبلاغ"],
    "اصفهان": ["اصفهان", "کاشان", "شاهین‌شهر", "نجف‌آباد", "شهرضا", "خمینی‌شهر", "مبارکه", "فلاورجان", "گز", "گلپایگان", "برخوار و میمه", "زرین‌شهر", "لنجان", "آران و بیدگل", "تیران و کرون", "نائین", "اردستان", "نطنز", "داران", "سمیرم", "خوانسار", "فریدون‌شهر", "دیزیچه", "خور بیابانک"],
    "فارس": ["شیراز", "لارستان", "کازرون", "لامرد", "آباده", "مرودشت", "جهرم", "داراب", "فیروزآباد", "فسا", "گراش", "نورآباد ممسنی", "سپیدان", "اقلید", "ممسنی", "قیر و کارزین", "ارسنجان", "استهبان", "نیریز", "کوار", "بوانات", "خنج", "خرامه", "خرم‌بید", "رستم"],
    "مازندران": ["ساری", "بابل", "آمل", "قائمشهر", "تنکابن", "چالوس", "نوشهر", "بابلسر", "رامسر", "نور", "محمودآباد", "بهشهر", "فریدون‌کنار", "جویبار", "نکا", "ساوادکوه", "نشتارود", "هادی‌شهر", "گلوگاه"],
    "خراسان رضوی": ["مشهد", "نیشابور", "تربت حیدریه", "سبزوار", "گناباد", "قوچان", "تربت جام", "کاشمر", "طرقبه و شاندیز", "تایباد", "خواف", "سرخس", "چناران", "فریمان", "فیروزه", "بردسکن", "درگز", "مه‌ولات", "بجستان", "جغتای", "خلیل‌آباد", "زاوه", "رشتخوار", "داورزن", "باخرز"],
    "آذربایجان شرقی": ["تبریز", "بناب", "مراغه", "میانه", "شبستر", "مرند", "جلفا", "اهر", "اسکو", "سراب", "ملکان", "آذرشهر", "هشترود", "چاراویماق", "عجب‌شیر", "ورزقان", "هریس", "بستان‌آباد", "کلیبر"],
    "آذربایجان غربی": ["ارومیه", "بوکان", "خوی", "مهاباد", "ماکو", "میاندوآب", "سردشت", "پیرانشهر", "شاهین‌دژ", "تکاب", "اشنویه", "چالدران", "چایپاره", "نقده", "سلماس", "پلدشت", "شوط"],
    "خوزستان": ["اهواز", "بندر ماهشهر", "دزفول", "بهبهان", "آبادان", "مسجدسلیمان", "امیدیه", "شوشتر", "ماهشهر", "شوش", "رامهرمز", "ایذه", "خرمشهر", "هندیجان", "لالی", "باغ‌ملک", "شادگان", "دشت آزادگان", "گتوند", "هویزه", "سوسنگرد"],
    "کرمان": ["کرمان", "سیرجان", "رفسنجان", "شهربابک", "جیرفت", "بم", "انار", "بافت", "زرند", "بردسیر", "عنبرآباد", "فهرج", "راور", "رابر", "منوجان"],
    "همدان": ["همدان", "ملایر", "نهاوند", "رزن", "تویسرکان", "کبودراهنگ", "بهار"],
    "گیلان": ["رشت", "لاهیجان", "بندرانزلی", "رودسر", "تالش", "آستارا", "لنگرود", "ماسال", "آستانه اشرفیه", "صومعه‌سرا", "فومن", "رودبار", "رضوانشهر", "املش", "شفت"],
    "قزوین": ["قزوین", "آبیک", "البرز", "تاکستان", "بوئین‌زهرا"],
    "گلستان": ["گرگان", "گنبد کاووس", "علی‌آباد", "بندر ترکمن", "رامیان", "کلاله", "بندر گز", "آق‌قلا", "آزادشهر", "مینودشت", "گالیکش", "ترکمن", "کردکوی", "گمیشان"],
    "یزد": ["یزد", "اردکان", "میبد", "طبس", "ابرکوه", "مهریز", "بافق", "خاتم"],
    "مرکزی": ["اراک", "ساوه", "دلیجان", "خمین", "محلات", "زرندیه", "شازند", "آشتیان", "خنداب", "فراهان", "تفرش", "کمیجان", "خنداب"],
    "قم": ["قم"],
    "کرمانشاه": ["کرمانشاه", "اسلام‌آباد غرب", "صحنه", "جوانرود", "کنگاور", "روانسر", "سنقر", "گیلانغرب", "سرپل ذهاب", "قصرشیرین", "پاوه", "ثلاث باباجانی", "دالاهو", "هرسین"],
    "اردبیل": ["اردبیل", "پارس آباد", "مشگین‌شهر", "گرمی", "خلخال", "نمین", "بیله‌سوار"],
    "هرمزگان": ["بندرعباس", "قشم", "بستک", "کیش", "بندرلنگه", "میناب", "ابوموسی", "خمیر"],
    "بوشهر": ["بوشهر", "جم", "کنگان", "گناوه", "دشتستان", "دشتی", "دیر", "دیلم", "تنگستان"],
    "سمنان": ["سمنان", "شاهرود", "گرمسار", "دامغان", "مهدی‌شهر", "سرخه"],
    "کردستان": ["سنندج", "بانه", "مریوان", "سقز", "بیجار", "قروه", "دیواندره", "دهگلان"],
    "چهارمحال و بختیاری": ["شهرکرد", "لردگان", "بروجن", "فارسان", "کوهرنگ", "اردل", "کیار"],
    "لرستان": ["خرم‌آباد", "بروجرد", "کوهدشت", "الیگودرز", "پلدختر", "نورآباد", "دورود", "ازنا", "دوره", "الشتر", "سلسله"],
    "خراسان شمالی": ["بجنورد", "اسفراین", "شیروان", "مانه و سملقان", "جاجرم", "گرمه"],
    "سیستان و بلوچستان": ["زاهدان", "ایرانشهر", "چابهار", "سراوان", "دلگان", "خاش", "زابل", "زهک", "سرباز", "نیکشهر"],
    "خراسان جنوبی": ["بیرجند", "قائنات", "سربیشه", "سرایان", "فردوس", "نهبندان", "بشرویه"],
    "ایلام": ["ایلام", "شیروان چرداول", "دهلران", "مهران"],
    "کهگیلویه و بویراحمد": ["یاسوج", "گچساران", "کهگیلویه", "بویراحمد", "دنا", "بهمئی", "چرام"],
}

def deduplicate(records):
    seen = set()
    unique = []
    for r in records:
        if r["phone"] not in seen:
            seen.add(r["phone"])
            unique.append(r)
    return unique

def save_csv(records, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["phone", "name", "address", "city", "category", "source", "seller_type"],
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(records)

def save_json(records, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

def save_txt(records, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# استخراج شماره تلفن - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"# تعداد: {len(records)}\n\n")
        for i, r in enumerate(records, 1):
            seller = r.get("seller_type")
            seller_label = f"  |  {'نمایشگاه' if seller == 'dealer' else 'شخصی'}" if seller else ""
            f.write(f"{i}. {r['phone']}  |  {r['name']}  |  {r.get('address', '')}  |  {r['city']}{seller_label}\n")

def save_results(results, category, city):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_cat = category.replace(" ", "_").replace("/", "-")
    safe_city = city.replace(" ", "_")
    base = f"output/{safe_cat}_{safe_city}_{ts}"
    os.makedirs("output", exist_ok=True)
    save_csv(results, base + ".csv")
    save_json(results, base + ".json")
    save_txt(results, base + ".txt")
    return base + ".csv", base + ".json", base + ".txt"

def start_ui(port=5050):
    import http.server
    import urllib.parse

    scrape_state = {"running": False, "progress": 0, "total": 0}

    class Handler(http.server.BaseHTTPRequestHandler):

        def log_message(self, format, *args):
            pass

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(get_html().encode("utf-8"))
            elif parsed.path == "/provinces":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                data = {k: {"cities": v["cities"], "lat": v["lat"], "lng": v["lng"]} for k, v in PROVINCES.items()}
                self.wfile.write(json.dumps(data, ensure_ascii=False).encode())
            elif parsed.path == "/bama-provinces":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(BAMA_PROVINCES, ensure_ascii=False).encode())
            elif parsed.path == "/output":
                files = []
                if os.path.exists("output"):
                    for f in sorted(os.listdir("output"), reverse=True):
                        files.append(f)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(files).encode())
            elif parsed.path == "/progress":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(scrape_state).encode())
            elif parsed.path.startswith("/download/"):
                fname = urllib.parse.unquote(parsed.path[len("/download/"):])
                fname = os.path.basename(fname)
                fpath = os.path.join("output", fname)
                if os.path.exists(fpath):
                    self.send_response(200)
                    encoded_name = urllib.parse.quote(fname)
                    self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded_name}")
                    self.send_header("Content-Type", "application/octet-stream")
                    self.end_headers()
                    with open(fpath, "rb") as f:
                        self.wfile.write(f.read())
                else:
                    self.send_response(404)
                    self.end_headers()
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path == "/scrape":
                if scrape_state["running"]:
                    self.send_response(409)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "در حال اجرا است"}).encode())
                    return

                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length))
                category = body.get("category", "")
                city = body.get("city", "")
                count = int(body.get("count", 50))
                lat = body.get("lat")
                lng = body.get("lng")

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()

                scrape_state["running"] = True
                scrape_state["progress"] = 0
                scrape_state["total"] = count

                def progress_cb(current, total):
                    scrape_state["progress"] = current
                    scrape_state["total"] = total

                try:
                    result = scrape_google_maps(
                        category=category,
                        city=city,
                        max_count=count,
                        lat=lat,
                        lng=lng,
                        progress_callback=progress_cb,
                    )
                    results = deduplicate(result.get("results", []))
                    total_found = result.get("total_found", len(results))

                    paths = save_results(results, category, city) if results else []
                    resp = {
                        "count": len(results),
                        "total_listings": total_found,
                        "requested": count,
                        "results": results,
                        "files": [os.path.basename(p) for p in paths] if paths else [],
                        "debug": result.get("debug", []),
                    }
                    if result.get("error") and len(results) == 0:
                        resp["error"] = result["error"]
                except Exception as e:
                    resp = {"error": str(e), "count": 0, "results": [], "files": [], "total_listings": 0, "requested": count, "debug": []}
                finally:
                    scrape_state["running"] = False
                    scrape_state["progress"] = 0

                self.wfile.write(json.dumps(resp, ensure_ascii=False).encode("utf-8"))

            elif self.path == "/scrape-bama":
                if scrape_state["running"]:
                    self.send_response(409)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "در حال اجرا است"}).encode())
                    return

                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length))
                mobile = body.get("mobile", "").strip()
                province = body.get("province", "")
                city = body.get("city", "")
                count = int(body.get("count", 50))
                ad_type = body.get("ad_type", "")
                if ad_type not in ("personal", "dealer"):
                    ad_type = ""

                if not mobile or len(mobile) < 10:
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "شماره موبایل وارد نشده"}).encode())
                    return

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()

                scrape_state["running"] = True
                scrape_state["progress"] = 0
                scrape_state["total"] = count

                def bama_progress_cb(current, total):
                    scrape_state["progress"] = current
                    scrape_state["total"] = total

                try:
                    result = scrape_bama(
                        mobile=mobile,
                        province=province,
                        city=city,
                        max_count=count,
                        ad_type=ad_type,
                        progress_callback=bama_progress_cb,
                    )
                    results = deduplicate(result.get("results", []))
                    total_found = result.get("total_found", len(results))

                    paths = save_results(results, "بامااتومبیل", city) if results else []
                    resp = {
                        "count": len(results),
                        "total_listings": total_found,
                        "requested": count,
                        "results": results,
                        "files": [os.path.basename(p) for p in paths] if paths else [],
                        "debug": result.get("debug", []),
                    }
                    if result.get("error") and len(results) == 0:
                        resp["error"] = result["error"]
                except Exception as e:
                    resp = {"error": str(e), "count": 0, "results": [], "files": [], "total_listings": 0, "requested": count, "debug": []}
                finally:
                    scrape_state["running"] = False
                    scrape_state["progress"] = 0

                self.wfile.write(json.dumps(resp, ensure_ascii=False).encode("utf-8"))

            else:
                self.send_response(404)
                self.end_headers()

    server = http.server.HTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"\n  ✅ Phone Scraper آماده است → {url}")
    print("  برای بستن Ctrl+C بزنید\n")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  سرور بسته شد.")

def get_html():
    categories_json = json.dumps(CATEGORIES, ensure_ascii=False)
    provinces_json = json.dumps(
        {k: {"cities": v["cities"], "lat": v["lat"], "lng": v["lng"]} for k, v in PROVINCES.items()},
        ensure_ascii=False
    )
    bama_provinces_json = json.dumps(BAMA_PROVINCES, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>📍 Phone Scraper — گوگل مپ + باما</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

:root {{
  --bg:       #080b12;
  --surface:  #0e1320;
  --surface2: #141928;
  --surface3: #1a2035;
  --border:   #1e2840;
  --border2:  #283452;
  --text:     #e2e8f8;
  --text2:    #7b8ab0;
  --text3:    #4a5578;
  --accent:   #3b82f6;
  --accent2:  #60a5fa;
  --glow:     rgba(59,130,246,0.25);
  --green:    #22c55e;
  --green-bg: rgba(34,197,94,0.08);
  --amber:    #f59e0b;
  --amber-bg: rgba(245,158,11,0.08);
  --red:      #ef4444;
  --red-bg:   rgba(239,68,68,0.08);
  --map-h:    300px;
  --r: 12px;
  --r-sm: 8px;
  --tr: 0.18s cubic-bezier(.4,0,.2,1);
}}

body {{
  font-family: 'Vazirmatn', sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height: 100vh;
  font-size: 13.5px;
  line-height: 1.6;
}}

.shell {{
  display: grid;
  grid-template-columns: 380px 1fr;
  min-height: 100vh;
}}

.panel {{
  background: var(--surface);
  border-left: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  height: 100vh;
  position: sticky;
  top: 0;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--border2) transparent;
}}

.panel-inner {{
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 18px;
  flex: 1;
}}

.canvas {{
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  background: var(--bg);
  overflow-y: auto;
}}

.brand {{
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}}

.brand-mark {{
  width: 46px; height: 46px;
  background: linear-gradient(135deg, #1d4ed8, #3b82f6);
  border-radius: 14px;
  display: flex; align-items: center; justify-content: center;
  font-size: 22px;
  box-shadow: 0 0 24px var(--glow), inset 0 1px 0 rgba(255,255,255,0.1);
  flex-shrink: 0;
}}

.brand h1 {{ font-size: 17px; font-weight: 800; letter-spacing: -0.03em; }}

.brand-sub {{
  font-size: 11.5px; color: var(--text2); margin-top: 2px;
  display: flex; align-items: center; gap: 6px;
}}

.brand-badge {{
  background: rgba(59,130,246,0.15); color: var(--accent2);
  border: 1px solid rgba(59,130,246,0.3);
  border-radius: 20px; padding: 1px 8px; font-size: 10.5px; font-weight: 600;
}}

.sec {{ display: flex; flex-direction: column; gap: 8px; }}

.sec-label {{
  font-size: 10.5px; font-weight: 700; color: var(--text2);
  text-transform: uppercase; letter-spacing: 0.1em;
  display: flex; align-items: center; gap: 8px;
}}

.sec-label::before {{
  content: ''; width: 3px; height: 14px;
  background: var(--accent); border-radius: 2px;
  box-shadow: 0 0 8px var(--glow);
}}

.chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}

.chip {{
  border: 1px solid var(--border2); border-radius: 20px;
  padding: 5px 13px; font-size: 12.5px; cursor: pointer;
  transition: all var(--tr); background: var(--surface2);
  color: var(--text2); user-select: none; font-family: inherit;
}}
.chip:hover {{ border-color: var(--accent); color: var(--text); }}
.chip.on {{
  border-color: var(--accent); background: rgba(59,130,246,0.12);
  color: var(--accent2); font-weight: 600;
}}

.sel-wrap {{ position: relative; }}
.sel-wrap select {{
  width: 100%; appearance: none;
  background: var(--surface2); border: 1px solid var(--border2);
  border-radius: var(--r-sm); padding: 10px 36px 10px 14px;
  font-size: 13px; color: var(--text); font-family: inherit;
  cursor: pointer; transition: border-color var(--tr); outline: none;
}}
.sel-wrap select:focus, .sel-wrap select:hover {{ border-color: var(--accent); }}
.sel-wrap::after {{
  content: '▾'; position: absolute; left: 12px; top: 50%;
  transform: translateY(-50%); color: var(--text2); pointer-events: none;
}}
.sel-wrap select option {{ background: var(--surface2); color: var(--text); }}

.city-grid {{
  display: grid; grid-template-columns: repeat(2, 1fr);
  gap: 5px; max-height: 160px; overflow-y: auto;
  scrollbar-width: thin; scrollbar-color: var(--border2) transparent;
}}

.city-item {{
  border: 1px solid var(--border); border-radius: var(--r-sm);
  padding: 7px 10px; font-size: 12px; cursor: pointer;
  transition: all var(--tr); background: var(--surface2);
  color: var(--text2); text-align: center; user-select: none;
}}
.city-item:hover {{ border-color: var(--accent); color: var(--text); }}
.city-item.on {{
  border-color: var(--accent); background: rgba(59,130,246,0.12);
  color: var(--accent2); font-weight: 600;
}}

/* نقشه فقط برای گوگل مپ */
.map-container {{
  border: 1px solid var(--border2); border-radius: var(--r);
  overflow: hidden; height: var(--map-h); position: relative;
}}
#map {{ width: 100%; height: 100%; }}

.map-hint {{
  position: absolute; bottom: 8px; right: 8px;
  background: rgba(8,11,18,0.85); backdrop-filter: blur(8px);
  border: 1px solid var(--border2); border-radius: var(--r-sm);
  padding: 6px 10px; font-size: 11px; color: var(--text2);
  z-index: 999; pointer-events: none;
}}

/* اطلاعات نقطه انتخاب شده */
.map-pin-info {{
  display: flex; align-items: center; gap: 8px;
  padding: 8px 12px;
  background: rgba(59,130,246,0.08);
  border: 1px solid rgba(59,130,246,0.25);
  border-radius: var(--r-sm); font-size: 12px; color: var(--accent2);
}}

.loc-info {{
  display: flex; align-items: center; gap: 8px;
  padding: 7px 12px;
  background: rgba(34,197,94,0.08);
  border: 1px solid rgba(34,197,94,0.25);
  border-radius: var(--r-sm); font-size: 12px; color: var(--green);
}}

.slider-row {{ display: flex; align-items: center; gap: 12px; }}
.slider-row input[type=range] {{ flex: 1; accent-color: var(--accent); cursor: pointer; }}
.slider-val {{ font-size: 20px; font-weight: 800; min-width: 48px; text-align: center; color: var(--accent2); }}

.run-btn {{
  width: 100%; padding: 14px; font-size: 14.5px; font-weight: 700;
  border-radius: var(--r); border: none;
  background: linear-gradient(135deg, #1d4ed8, #3b82f6);
  color: #fff; cursor: pointer;
  display: flex; align-items: center; justify-content: center; gap: 10px;
  transition: all var(--tr); box-shadow: 0 4px 24px var(--glow);
  font-family: inherit; letter-spacing: 0.02em; margin-top: auto;
}}
.run-btn:hover {{ transform: translateY(-2px); box-shadow: 0 8px 32px var(--glow); }}
.run-btn:active {{ transform: translateY(0); }}
.run-btn:disabled {{ opacity: 0.45; cursor: not-allowed; transform: none; box-shadow: none; }}

.tab-btn {{
  flex: 1; padding: 9px 14px; font-size: 13px; font-weight: 600;
  border-radius: var(--r-sm); border: 1.5px solid var(--border2);
  background: var(--surface2); color: var(--text2);
  cursor: pointer; font-family: inherit; transition: all var(--tr);
}}
.tab-btn:hover {{ border-color: var(--accent); color: var(--accent2); }}
.tab-active {{ background: rgba(59,130,246,0.12); border-color: var(--accent); color: var(--accent2); }}

.card {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--r); padding: 18px 20px;
}}
.card-head {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }}
.card-title {{
  font-size: 11px; font-weight: 700; color: var(--text2);
  text-transform: uppercase; letter-spacing: 0.1em;
  display: flex; align-items: center; gap: 8px;
}}

.status {{
  border-radius: var(--r-sm); padding: 13px 16px; font-size: 13px;
  display: flex; align-items: flex-start; gap: 10px;
  border: 1px solid transparent; line-height: 1.5;
}}
.status-idle {{ background: var(--surface2); color: var(--text2); border-color: var(--border); }}
.status-run {{ background: var(--amber-bg); color: var(--amber); border-color: rgba(245,158,11,0.25); }}
.status-ok {{ background: var(--green-bg); color: var(--green); border-color: rgba(34,197,94,0.25); }}
.status-warn {{ background: rgba(245,158,11,0.1); color: var(--amber); border-color: rgba(245,158,11,0.3); }}
.status-err {{ background: var(--red-bg); color: var(--red); border-color: rgba(239,68,68,0.25); }}

.progress-track {{ height: 4px; background: var(--border); border-radius: 2px; overflow: hidden; margin-top: 10px; }}
.progress-fill {{ height: 100%; background: linear-gradient(90deg, #1d4ed8, #60a5fa); border-radius: 2px; transition: width 0.3s ease; }}

.stats-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
.stat {{ background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-sm); padding: 14px; text-align: center; }}
.stat-n {{ font-size: 28px; font-weight: 800; color: var(--accent2); line-height: 1; }}
.stat-n.green {{ color: var(--green); }}
.stat-n.amber {{ color: var(--amber); }}
.stat-l {{ font-size: 10.5px; color: var(--text2); margin-top: 5px; }}

.alert-box {{
  display: flex; align-items: flex-start; gap: 10px;
  padding: 12px 14px; border-radius: var(--r-sm); font-size: 12.5px; line-height: 1.5;
}}
.alert-info {{ background: rgba(59,130,246,0.08); border: 1px solid rgba(59,130,246,0.25); color: var(--accent2); }}
.alert-warn {{ background: var(--amber-bg); border: 1px solid rgba(245,158,11,0.3); color: var(--amber); }}

.tbl-wrap {{ overflow-x: auto; border-radius: var(--r-sm); }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th {{
  text-align: right; padding: 9px 12px; font-size: 10.5px; font-weight: 700;
  color: var(--text2); text-transform: uppercase; letter-spacing: 0.08em;
  border-bottom: 1px solid var(--border); white-space: nowrap; background: var(--surface2);
}}
td {{ padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: middle; }}
tr:last-child td {{ border-bottom: none; }}
tr:hover td {{ background: var(--surface2); }}
.phone-cell {{ font-family: 'Courier New', monospace; font-weight: 700; font-size: 14px; color: var(--accent2); letter-spacing: 0.04em; direction: ltr; text-align: left; }}
.addr-cell {{ font-size: 11.5px; color: var(--text2); max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.badge {{ display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; white-space: nowrap; }}
.badge-blue {{ background: rgba(59,130,246,0.12); color: var(--accent2); border: 1px solid rgba(59,130,246,0.25); }}
.badge-green {{ background: var(--green-bg); color: var(--green); border: 1px solid rgba(34,197,94,0.25); }}

.files-list {{ display: flex; flex-direction: column; gap: 8px; }}
.file-row {{ display: flex; align-items: center; gap: 12px; padding: 10px 14px; border: 1px solid var(--border); border-radius: var(--r-sm); background: var(--surface2); transition: border-color var(--tr); }}
.file-row:hover {{ border-color: var(--accent); }}
.file-icon {{ font-size: 20px; flex-shrink: 0; }}
.file-name {{ font-size: 11.5px; flex: 1; font-family: monospace; color: var(--text2); }}
.dl-btn {{ padding: 5px 13px; font-size: 12px; border: 1px solid var(--accent); border-radius: var(--r-sm); background: rgba(59,130,246,0.1); cursor: pointer; text-decoration: none; color: var(--accent2); font-family: inherit; font-weight: 600; transition: all var(--tr); white-space: nowrap; }}
.dl-btn:hover {{ background: rgba(59,130,246,0.2); }}

.spin {{ width: 16px; height: 16px; border: 2px solid currentColor; border-top-color: transparent; border-radius: 50%; animation: rotate 0.7s linear infinite; flex-shrink: 0; }}
@keyframes rotate {{ to {{ transform: rotate(360deg); }} }}

.empty {{ display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px; padding: 4rem 2rem; color: var(--text2); text-align: center; }}
.empty-icon {{ font-size: 52px; opacity: 0.35; }}
.empty-title {{ font-size: 15px; font-weight: 600; color: var(--text); }}
.empty-sub {{ font-size: 13px; color: var(--text2); max-width: 320px; }}

@media (max-width: 900px) {{
  .shell {{ grid-template-columns: 1fr; }}
  .panel {{ position: static; height: auto; }}
  .stats-row {{ grid-template-columns: repeat(2, 1fr); }}
}}

::-webkit-scrollbar {{ width: 5px; height: 5px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{ background: var(--border2); border-radius: 4px; }}
.leaflet-container {{ background: #e8eaed !important; font-family: 'Vazirmatn', sans-serif; }}
</style>
</head>
<body>
<div class="shell">

<!-- PANEL -->
<div class="panel">
<div class="panel-inner">

  <div class="brand">
    <div class="brand-mark">📍</div>
    <div>
      <h1>Phone Scraper</h1>
      <div class="brand-sub">
        <span>گوگل مپ + بامااتومبیل</span>
        <span class="brand-badge">نسخه ۶</span>
      </div>
    </div>
  </div>

  <!-- تب‌های منبع -->
  <div class="sec">
    <div class="sec-label">منبع استخراج</div>
    <div style="display:flex;gap:8px;margin-top:4px">
      <button class="tab-btn tab-active" id="tabGmap" onclick="switchTab('gmap')">🗺️ گوگل مپ</button>
      <button class="tab-btn" id="tabBama" onclick="switchTab('bama')">🚗 بامااتومبیل</button>
    </div>
  </div>

  <!-- موبایل باما -->
  <div id="bamaSection" style="display:none">
    <div class="sec">
      <div class="sec-label">شماره موبایل برای ورود</div>
      <input type="tel" id="bamaMobile" placeholder="مثال: 09120000000"
        style="width:100%;padding:10px 14px;background:var(--surface3);border:1.5px solid var(--border2);
        border-radius:var(--r-sm);color:var(--text);font-family:inherit;font-size:14px;direction:ltr;
        text-align:left;outline:none;transition:border var(--tr)"
        onfocus="this.style.borderColor='var(--accent)'"
        onblur="this.style.borderColor='var(--border2)'">
      <div style="font-size:11.5px;color:var(--text2);margin-top:4px">
        ⚠️ پس از کلیک «شروع»، مرورگر باز می‌شود و کد تأیید پیامک می‌شود
      </div>
    </div>
    <div class="sec">
      <div class="sec-label">نوع آگهی</div>
      <div style="display:flex;gap:8px;margin-top:4px">
        <button type="button" class="tab-btn tab-active" id="bamaTypePersonal" onclick="setBamaAdType('personal')">👤 آگهی‌های شخصی</button>
        <button type="button" class="tab-btn" id="bamaTypeDealer" onclick="setBamaAdType('dealer')">🏢 آگهی‌های نمایشگاه‌ها</button>
      </div>
    </div>
  </div>

  <!-- دسته‌بندی (فقط گوگل مپ) -->
  <div class="sec" id="catSection">
    <div class="sec-label">دسته‌بندی</div>
    <div class="chips" id="cats"></div>
  </div>

  <!-- استان و شهر -->
  <div class="sec">
    <div class="sec-label">استان و شهر</div>
    <div class="sel-wrap">
      <select id="provSel" onchange="onProv()">
        <option value="">انتخاب استان...</option>
      </select>
    </div>
    <div class="city-grid" id="cityGrid" style="display:none"></div>
    <div class="loc-info" id="locInfo" style="display:none">
      <span>✅</span>
      <span id="locText"></span>
    </div>
  </div>

  <!-- نقشه (فقط گوگل مپ) -->
  <div class="sec" id="mapSection">
    <div class="sec-label">یا روی نقشه کلیک کنید</div>
    <div class="map-container">
      <div id="map"></div>
      <div class="map-hint">📌 کلیک روی نقشه = انتخاب مختصات جستجو</div>
    </div>
    <div class="map-pin-info" id="mapPinInfo" style="display:none">
      <span>📌</span>
      <span id="mapPinText"></span>
    </div>
  </div>

  <!-- تعداد -->
  <div class="sec">
    <div class="sec-label">تعداد شماره درخواستی</div>
    <div class="slider-row">
      <input type="range" id="cntSlider" min="10" max="500" step="10" value="100" oninput="onSlider()">
      <span class="slider-val" id="cntVal">100</span>
    </div>
  </div>

  <button class="run-btn" id="runBtn" onclick="go()">
    <span id="runIco">▶</span>
    <span id="runTxt">شروع استخراج</span>
  </button>

</div>
</div>

<!-- CANVAS -->
<div class="canvas">

  <div class="card">
    <div class="card-head"><div class="card-title">📡 وضعیت</div></div>
    <div class="status status-idle" id="statusBox"><span>آماده — دسته‌بندی و شهر را انتخاب کنید</span></div>
    <div class="progress-track" id="progTrack" style="display:none">
      <div class="progress-fill" id="progFill" style="width:0%"></div>
    </div>
  </div>

  <div class="stats-row" id="statsRow" style="display:none">
    <div class="stat"><div class="stat-n green" id="sFound">0</div><div class="stat-l">شماره استخراج شد</div></div>
    <div class="stat"><div class="stat-n" id="sReq">0</div><div class="stat-l">تعداد درخواستی</div></div>
    <div class="stat"><div class="stat-n amber" id="sListings">0</div><div class="stat-l">نتیجه یافت شد</div></div>
    <div class="stat"><div class="stat-n" id="sTime">-</div><div class="stat-l">زمان (ثانیه)</div></div>
  </div>

  <div id="coverAlert" style="display:none"></div>

  <div class="card" id="tableCard" style="display:none">
    <div class="card-head">
      <div class="card-title">📋 نتایج</div>
      <span id="tableLabel" style="font-size:12px;color:var(--text2)"></span>
      <button type="button" id="copyAllBtn" onclick="copyAllNumbers()"
        style="margin-inline-start:auto;padding:6px 14px;border-radius:var(--r-sm);border:1.5px solid var(--border2);
        background:var(--surface3);color:var(--text);font-family:inherit;font-size:12.5px;cursor:pointer">
        📋 کپی همه شماره‌ها
      </button>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead><tr>
          <th>#</th><th>شماره تلفن</th><th>نام</th><th>آدرس</th><th>شهر</th><th>منبع</th>
        </tr></thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
  </div>

  <div class="card" id="filesCard" style="display:none">
    <div class="card-head">
      <div class="card-title">💾 خروجی</div>
      <span style="font-size:11px;color:var(--text2)">قابل دانلود</span>
    </div>
    <div class="files-list" id="filesList"></div>
  </div>

  <div class="empty" id="emptyState">
    <div class="empty-icon">🗺️</div>
    <div class="empty-title">آماده استخراج</div>
    <div class="empty-sub">منبع، دسته‌بندی، شهر و تعداد را از پنل انتخاب کنید</div>
  </div>

</div>
</div>

<script>
const CATEGORIES = {categories_json};
const PROVINCES  = {provinces_json};
const BAMA_PROVINCES = {bama_provinces_json};

let selCat = '', selCity = '', selProv = '';
let mapLat = null, mapLng = null;
let count = 100;
let running = false;
let t0 = null;
let progInterval = null;
let mapMarker = null;
let activeTab = 'gmap';
let bamaAdType = 'personal';
let lastResults = [];

// ── نقشه ──
const map = L.map('map', {{ center: [32.4, 53.7], zoom: 5, zoomControl: true, attributionControl: false }});
const tileLayer = L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{ maxZoom: 18, subdomains: 'abcd' }});
tileLayer.addTo(map);

let tileErrCount = 0, fellBack = false;
tileLayer.on('tileerror', function() {{
  tileErrCount++;
  if (tileErrCount > 4 && !fellBack) {{
    fellBack = true; map.removeLayer(tileLayer);
    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{ maxZoom: 19, subdomains: 'abc' }}).addTo(map);
  }}
}});

const pinIcon = L.divIcon({{
  className: '',
  html: '<div style="width:20px;height:20px;background:#3b82f6;border:3px solid #60a5fa;border-radius:50%;box-shadow:0 0 14px rgba(59,130,246,0.8)"></div>',
  iconSize: [20,20], iconAnchor: [10,10],
}});

map.on('click', function(e) {{
  mapLat = e.latlng.lat;
  mapLng = e.latlng.lng;
  if (mapMarker) mapMarker.remove();
  mapMarker = L.marker([mapLat, mapLng], {{icon: pinIcon}}).addTo(map);

  // نزدیک‌ترین استان رو باز کن ولی نقطه دقیق کلیک رو حفظ کن
  const np = nearestProvince(mapLat, mapLng);
  selectProvince(np, true);

  document.getElementById('mapPinInfo').style.display = 'flex';
  document.getElementById('mapPinText').textContent =
    '📍 مختصات انتخاب شد (' + mapLat.toFixed(4) + ', ' + mapLng.toFixed(4) + ') — استان: ' + np;
}});

function nearestProvince(lat, lng) {{
  let best = null, bestD = Infinity;
  Object.keys(PROVINCES).forEach(p => {{
    const d = Math.pow(PROVINCES[p].lat - lat, 2) + Math.pow(PROVINCES[p].lng - lng, 2);
    if (d < bestD) {{ bestD = d; best = p; }}
  }});
  return best;
}}

// ── کپی همه شماره‌ها ──
async function copyAllNumbers() {{
  if (!lastResults.length) return;
  const text = lastResults.map(r => r.phone).join('\\n');
  const btn = document.getElementById('copyAllBtn');
  const original = btn.textContent;
  try {{
    await navigator.clipboard.writeText(text);
    btn.textContent = '✅ کپی شد';
  }} catch (e) {{
    // fallback برای مرورگرهایی که navigator.clipboard در دسترس نیست
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {{ document.execCommand('copy'); btn.textContent = '✅ کپی شد'; }}
    catch (e2) {{ btn.textContent = '❌ کپی نشد'; }}
    document.body.removeChild(ta);
  }}
  setTimeout(() => {{ btn.textContent = original; }}, 1800);
}}

// ── نوع آگهی باما (شخصی / نمایشگاه) ──
function setBamaAdType(t) {{
  bamaAdType = t;
  document.getElementById('bamaTypePersonal').className = 'tab-btn' + (t === 'personal' ? ' tab-active' : '');
  document.getElementById('bamaTypeDealer').className = 'tab-btn' + (t === 'dealer' ? ' tab-active' : '');
}}

// ── تب‌ها ──
function switchTab(tab) {{
  activeTab = tab;
  document.getElementById('tabGmap').className = 'tab-btn' + (tab === 'gmap' ? ' tab-active' : '');
  document.getElementById('tabBama').className = 'tab-btn' + (tab === 'bama' ? ' tab-active' : '');
  document.getElementById('bamaSection').style.display = tab === 'bama' ? 'block' : 'none';
  document.getElementById('catSection').style.display = tab === 'gmap' ? 'flex' : 'none';
  document.getElementById('mapSection').style.display = tab === 'gmap' ? 'flex' : 'none';

  // reset انتخاب
  selCity = ''; selProv = ''; mapLat = null; mapLng = null;
  if (mapMarker) {{ mapMarker.remove(); mapMarker = null; }}
  document.getElementById('provSel').value = '';
  document.getElementById('cityGrid').style.display = 'none';
  document.getElementById('cityGrid').innerHTML = '';
  document.getElementById('locInfo').style.display = 'none';
  document.getElementById('mapPinInfo').style.display = 'none';

  // پر کردن لیست استان‌ها بر اساس تب
  buildProvs();

  const idleMsg = tab === 'gmap' ? 'آماده — دسته‌بندی و شهر را انتخاب کنید' : 'آماده — شهر را از لیست استان‌های باما انتخاب کنید';
  setStatus('idle', idleMsg);
}}

// ── ساخت UI ──
function buildCats() {{
  const el = document.getElementById('cats');
  CATEGORIES.forEach(v => {{
    const c = document.createElement('div');
    c.className = 'chip'; c.textContent = v;
    c.onclick = () => {{
      el.querySelectorAll('.chip').forEach(x => x.classList.remove('on'));
      c.classList.add('on'); selCat = v;
    }};
    el.appendChild(c);
  }});
}}

function buildProvs() {{
  const sel = document.getElementById('provSel');
  sel.innerHTML = '<option value="">انتخاب استان...</option>';
  const provData = activeTab === 'gmap' ? PROVINCES : BAMA_PROVINCES;
  Object.keys(provData).sort().forEach(p => {{
    const o = document.createElement('option');
    o.value = p; o.textContent = p; sel.appendChild(o);
  }});
}}

function selectProvince(p, fromMap) {{
  selProv = p; selCity = '';
  document.getElementById('provSel').value = p;
  document.getElementById('locInfo').style.display = 'none';
  const grid = document.getElementById('cityGrid');
  grid.innerHTML = '';
  if (!p) {{ grid.style.display = 'none'; return; }}

  const provData = activeTab === 'gmap' ? PROVINCES : BAMA_PROVINCES;
  const cities = activeTab === 'gmap' ? provData[p].cities : provData[p];
  grid.style.display = 'grid';

  // فقط گوگل مپ روی نقشه fly می‌کند
  if (!fromMap && activeTab === 'gmap') {{
    const pdata = PROVINCES[p];
    map.flyTo([pdata.lat, pdata.lng], 8, {{duration: 1}});
  }}

  cities.forEach(city => {{
    const c = document.createElement('div');
    c.className = 'city-item'; c.textContent = city;
    c.onclick = () => selectCity(p, city, fromMap);
    grid.appendChild(c);
  }});

  if (cities.length === 1) grid.querySelector('.city-item').click();
}}

function selectCity(p, city, fromMap) {{
  document.getElementById('cityGrid').querySelectorAll('.city-item').forEach(x => x.classList.remove('on'));
  [...document.getElementById('cityGrid').querySelectorAll('.city-item')].find(x => x.textContent === city)?.classList.add('on');
  selCity = city;
  document.getElementById('locText').textContent = p + ' › ' + city;
  document.getElementById('locInfo').style.display = 'flex';

  // در گوگل مپ: اگر از نقشه کلیک نشده، مارکر روی مرکز استان بذار
  if (activeTab === 'gmap' && !fromMap) {{
    const pdata = PROVINCES[p];
    mapLat = pdata.lat; mapLng = pdata.lng;
    if (mapMarker) mapMarker.remove();
    mapMarker = L.marker([mapLat, mapLng], {{icon: pinIcon}}).addTo(map);
    map.flyTo([mapLat, mapLng], 10, {{duration: 0.8}});
  }}
}}

function onProv() {{
  const p = document.getElementById('provSel').value;
  // ریست نقطه نقشه فقط وقتی کاربر از dropdown انتخاب می‌کند
  if (activeTab === 'gmap') {{
    mapLat = null; mapLng = null;
    if (mapMarker) {{ mapMarker.remove(); mapMarker = null; }}
    document.getElementById('mapPinInfo').style.display = 'none';
  }}
  selectProvince(p, false);
}}

function onSlider() {{
  count = +document.getElementById('cntSlider').value;
  document.getElementById('cntVal').textContent = count;
}}

// ── وضعیت ──
let dbgIdx = 0;
function buildDebugToggle(lines) {{
  if (!lines || !lines.length) return '';
  const id = 'dbg' + (dbgIdx++);
  const html = lines.map(l => '<div>' + l.replace(/</g, '&lt;') + '</div>').join('');
  return '<div style="margin-top:8px"><a href="#" onclick="document.getElementById(\\'' + id + '\\').style.display=(document.getElementById(\\'' + id + '\\').style.display===\\'none\\'?\\'block\\':\\'none\\'); return false;" style="font-size:11.5px;color:var(--accent2);text-decoration:underline">نمایش جزئیات فنی</a>'
    + '<div id="' + id + '" style="display:none;margin-top:6px;padding:8px 10px;background:var(--surface3);border:1px solid var(--border2);border-radius:8px;font-size:11px;color:var(--text2);font-family:monospace;direction:ltr;text-align:left;max-height:180px;overflow-y:auto">' + html + '</div></div>';
}}

function setStatus(type, html, spinner) {{
  const b = document.getElementById('statusBox');
  b.className = 'status status-' + type;
  b.innerHTML = (spinner ? '<div class="spin"></div>' : '') + '<div>' + html + '</div>';
}}

function setProgress(cur, total) {{
  const pct = total > 0 ? Math.min(100, Math.round(cur / total * 100)) : 0;
  document.getElementById('progFill').style.width = pct + '%';
}}

async function pollProgress() {{
  try {{
    const r = await fetch('/progress');
    const d = await r.json();
    if (d.running) {{
      setProgress(d.progress, d.total);
      setStatus('run', 'در حال جستجو... ' + d.progress + ' از ' + d.total + ' شماره', true);
    }}
  }} catch(e) {{}}
}}

function resetUI() {{
  document.getElementById('runBtn').disabled = true;
  document.getElementById('runTxt').textContent = 'در حال استخراج...';
  document.getElementById('runIco').textContent = '⏳';
  document.getElementById('emptyState').style.display = 'none';
  document.getElementById('tableCard').style.display = 'none';
  document.getElementById('filesCard').style.display = 'none';
  document.getElementById('statsRow').style.display = 'none';
  document.getElementById('coverAlert').style.display = 'none';
  document.getElementById('progTrack').style.display = 'block';
  setProgress(0, count);
}}

function handleResults(d, elapsed, sourceName) {{
  if (d.error) {{
    setStatus('err', '❌ ' + d.error + buildDebugToggle(d.debug));
    document.getElementById('progTrack').style.display = 'none';
    return;
  }}
  const found = d.count, req = d.requested, listings = d.total_listings || found;
  document.getElementById('statsRow').style.display = 'grid';
  document.getElementById('sFound').textContent = found;
  document.getElementById('sReq').textContent = req;
  document.getElementById('sListings').textContent = listings;
  document.getElementById('sTime').textContent = elapsed;

  if (found === 0) {{
    setStatus('warn', '⚠️ هیچ شماره‌ای از ' + sourceName + ' استخراج نشد' + buildDebugToggle(d.debug));
    document.getElementById('progTrack').style.display = 'none';
    return;
  }}

  setProgress(found, req);
  if (found < req) {{
    setStatus('ok', '✅ ' + found + ' شماره از ' + sourceName + ' استخراج شد');
    const al = document.getElementById('coverAlert');
    al.style.display = 'block';
    al.innerHTML = '<div class="alert-box alert-warn"><span style="font-size:18px;flex-shrink:0">ℹ️</span><div><strong>' + found + '</strong> شماره از <strong>' + listings + '</strong> نتیجه استخراج شد.</div></div>';
  }} else {{
    setStatus('ok', '✅ دقیقاً ' + found + ' شماره از ' + sourceName + ' استخراج شد');
  }}

  if (d.results && d.results.length) {{
    lastResults = d.results;
    document.getElementById('tableCard').style.display = 'block';
    document.getElementById('tableLabel').textContent = '(' + d.results.length + ' شماره)';
    const tb = document.getElementById('tbody');
    tb.innerHTML = '';
    d.results.forEach((r, i) => {{
      const addr = r.address ? '<span title="' + r.address + '" class="addr-cell">' + r.address + '</span>' : '<span style="color:var(--text3)">—</span>';
      let srcBadge;
      if (r.source === 'باما') {{
        const typeLabel = r.seller_type === 'dealer' ? '🏢 نمایشگاه' : (r.seller_type === 'personal' ? '👤 شخصی' : '');
        srcBadge = '<span class="badge" style="background:rgba(245,158,11,0.12);color:#f59e0b;border:1px solid rgba(245,158,11,0.25)">🚗 باما' + (typeLabel ? ' · ' + typeLabel : '') + '</span>';
      }} else {{
        srcBadge = '<span class="badge badge-blue">🗺️ گوگل</span>';
      }}
      tb.innerHTML += '<tr><td style="color:var(--text3)">' + (i+1) + '</td><td class="phone-cell">' + r.phone + '</td>'
        + '<td style="max-width:160px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="' + r.name + '">' + r.name + '</td>'
        + '<td>' + addr + '</td><td><span class="badge badge-blue">' + r.city + '</span></td><td>' + srcBadge + '</td></tr>';
    }});
  }} else {{
    lastResults = [];
  }}

  if (d.files && d.files.length) {{
    document.getElementById('filesCard').style.display = 'block';
    const fl = document.getElementById('filesList');
    fl.innerHTML = '';
    const icons = {{ csv: '📊', json: '🔧', txt: '📄' }};
    d.files.forEach(f => {{
      const ext = f.split('.').pop();
      fl.innerHTML += '<div class="file-row"><span class="file-icon">' + (icons[ext] || '📄') + '</span>'
        + '<span class="file-name">' + f + '</span>'
        + '<a class="dl-btn" href="/download/' + f + '" download="' + f + '">⬇ دانلود</a></div>';
    }});
  }}
}}

async function go() {{
  if (running) return;

  if (activeTab === 'gmap') {{
    if (!selCat) {{ alert('لطفاً یک دسته‌بندی انتخاب کنید'); return; }}
    if (!selCity && !mapLat) {{ alert('لطفاً استان/شهر را انتخاب کنید یا روی نقشه کلیک کنید'); return; }}
  }} else {{
    const mob = document.getElementById('bamaMobile').value.trim();
    if (!mob || mob.length < 10) {{ alert('لطفاً شماره موبایل خود را وارد کنید'); return; }}
    if (!selCity) {{ alert('لطفاً استان و شهر را انتخاب کنید'); return; }}
  }}

  running = true; t0 = Date.now();
  resetUI();
  progInterval = setInterval(pollProgress, 1500);

  try {{
    let res, sourceName;

    if (activeTab === 'gmap') {{
      const cityName = selCity || ('مختصات: ' + (mapLat ? mapLat.toFixed(3) : '') + ',' + (mapLng ? mapLng.toFixed(3) : ''));
      setStatus('run', 'در حال جستجوی «' + selCat + '» در ' + cityName + ' از گوگل مپ...', true);
      const body = {{ category: selCat, city: selCity || '', count }};
      if (mapLat && mapLng) {{ body.lat = mapLat; body.lng = mapLng; }}
      res = await fetch('/scrape', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(body) }});
      sourceName = 'گوگل مپ';
    }} else {{
      const mobile = document.getElementById('bamaMobile').value.trim();
      setStatus('run', '🚗 مرورگر باز می‌شود — کد OTP را وارد کنید...', true);
      res = await fetch('/scrape-bama', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ mobile, province: selProv, city: selCity, count, ad_type: bamaAdType }}) }});
      sourceName = 'بامااتومبیل';
    }}

    const d = await res.json();
    clearInterval(progInterval);
    const elapsed = ((Date.now() - t0) / 1000).toFixed(1);
    handleResults(d, elapsed, sourceName);

  }} catch(e) {{
    clearInterval(progInterval);
    setStatus('err', '❌ خطای اتصال: ' + e.message);
    document.getElementById('progTrack').style.display = 'none';
  }}

  running = false;
  document.getElementById('runBtn').disabled = false;
  document.getElementById('runTxt').textContent = 'شروع استخراج';
  document.getElementById('runIco').textContent = '▶';
}}

buildCats();
buildProvs();
</script>
</body>
</html>"""

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Phone Scraper — گوگل مپ + باما")
    parser.add_argument("--port", type=int, default=5050)
    args = parser.parse_args()
    start_ui(args.port)

if __name__ == "__main__":
    main()
