

import re
import time
import random
import os
import json
import tempfile
import shutil
from typing import List, Dict, Optional
from collections import Counter

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
    PLAYWRIGHT_OK = True
except ImportError:
    PLAYWRIGHT_OK = False

DEFAULT_MOBILE = ""

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium-browser",
    "/usr/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]

CHROME_PROFILE_PATHS = [
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data"),
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome Beta\User Data"),
    os.path.expanduser("~/.config/google-chrome"),
    os.path.expanduser("~/.config/chromium"),
    os.path.expanduser("~/Library/Application Support/Google/Chrome"),
]

BAMA_BASE = "https://bama.ir"

def log(msg: str):
    print(f"[Bama] {msg}", flush=True)

def extract_phones(text: str) -> List[str]:
    if not text:
        return []
    clean = text.replace(' ', '').replace('-', '').replace('\u200c', '').replace('\u200f', '')
    for i, d in enumerate("۰۱۲۳۴۵۶۷۸۹"):
        clean = clean.replace(d, str(i))
    for i, d in enumerate("٠١٢٣٤٥٦٧٨٩"):
        clean = clean.replace(d, str(i))
    phones, seen, result = [], set(), []
    for p in [r'09[0-9]{9}', r'\+989[0-9]{9}', r'0[1-9][0-9]{9,10}']:
        phones.extend(re.findall(p, clean))
    for ph in phones:
        ph = ph.replace('+98', '0')
        if ph.startswith('98') and len(ph) == 12:
            ph = '0' + ph[2:]
        if ph.startswith('9') and len(ph) == 10:
            ph = '0' + ph
        if len(ph) == 11 and ph.startswith('0') and ph not in seen:
            result.append(ph)
            seen.add(ph)
    return result

def _find_chrome_exe():
    for path in CHROME_PATHS:
        if os.path.exists(path):
            return path
    return None

def _find_chrome_profile():
    for p in CHROME_PROFILE_PATHS:
        if os.path.isdir(p):
            return p
    return None

def _launch(pw):

    chrome_exe = _find_chrome_exe()
    profile_dir = _find_chrome_profile()

    args = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-blink-features=AutomationControlled",
        "--lang=fa-IR",
    ]

    if profile_dir:

        tmp_profile = os.path.join(tempfile.gettempdir(), "bama_chrome_profile")
        try:
            if os.path.exists(tmp_profile):
                shutil.rmtree(tmp_profile, ignore_errors=True)

            os.makedirs(tmp_profile, exist_ok=True)
            default_src = os.path.join(profile_dir, "Default")
            default_dst = os.path.join(tmp_profile, "Default")
            if os.path.isdir(default_src):
                os.makedirs(default_dst, exist_ok=True)
                for fname in ["Cookies", "Cookies-journal", "Login Data",
                              "Login Data-journal", "Local Storage",
                              "Session Storage", "IndexedDB", "Web Data"]:
                    src = os.path.join(default_src, fname)
                    dst = os.path.join(default_dst, fname)
                    if os.path.isfile(src):
                        shutil.copy2(src, dst)
                    elif os.path.isdir(src):
                        shutil.copytree(src, dst, dirs_exist_ok=True)
            log(f"✅ پروفایل Chrome کپی شد → {tmp_profile}")
            opts = dict(headless=False, args=args, user_data_dir=tmp_profile)
            if chrome_exe:
                opts["executable_path"] = chrome_exe
            ctx = pw.chromium.launch_persistent_context(**opts)
            log("✅ مرورگر با session قبلی باز شد")
            return ctx, True  
        except Exception as e:
            log(f"⚠️ کپی پروفایل شکست ({e}) — مرورگر بدون session")

    log("⚠️ پروفایل پیدا نشد — نیاز به لاگین دارد")
    launch_opts = dict(headless=False, args=args)
    if chrome_exe:
        launch_opts["executable_path"] = chrome_exe
    try:
        browser = pw.chromium.launch(**launch_opts)
    except Exception:
        browser = pw.chromium.launch(headless=False, args=args)
    ctx = browser.new_context(locale="fa-IR", timezone_id="Asia/Tehran")
    return ctx, False

def _do_login_if_needed(page, mobile: str, has_session: bool, debug_steps: list) -> bool:

    def step(msg):
        log(msg)
        debug_steps.append(msg)

    step("بررسی وضعیت لاگین...")
    page.goto(BAMA_BASE, timeout=30000)
    time.sleep(2)

    try:
        login_btn_visible = page.locator(
            "a[href*='/login'], button:has-text('ورود'), a:has-text('ورود به حساب')"
        ).first.is_visible(timeout=2000)
        if not login_btn_visible:
            step("✅ از قبل لاگین است — شروع اسکرپ")
            return True
    except Exception:
        pass

    step("لاگین نشده — رفتن به صفحه لاگین...")
    page.goto(f"{BAMA_BASE}/login", timeout=30000)
    time.sleep(2)

    phone_input = None
    for sel in ["input[type='tel']", "input[name='phone']", "input[name='mobile']",
                "input[placeholder*='موبایل']", "input[placeholder*='شماره']"]:
        try:
            el = page.locator(sel).first
            if el.count() > 0 and el.is_visible(timeout=1000):
                phone_input = el
                break
        except Exception:
            continue

    if not phone_input:
        for inp in page.locator("input:visible").all():
            t = (inp.get_attribute("type") or "text").lower()
            if t in ("text", "tel", "number", ""):
                phone_input = inp
                break

    if not phone_input:
        step("❌ فیلد موبایل پیدا نشد")
        return False

    phone_input.fill(mobile)
    time.sleep(0.5)

    for sel in ["button[type='submit']", "button:has-text('ارسال')",
                "button:has-text('ادامه')", "button:has-text('دریافت کد')"]:
        try:
            btn = page.locator(sel).first
            if btn.count() > 0 and btn.is_visible():
                btn.click(timeout=5000)
                step(f"کد ارسال شد")
                break
        except Exception:
            continue

    try:
        page.evaluate("""() => {
            if (document.getElementById('__confirm')) return;
            const b = document.createElement('button');
            b.id = '__confirm';
            b.innerText = '✅ وارد شدم — شروع اسکرپ';
            b.style.cssText = 'position:fixed;bottom:20px;left:50%;transform:translateX(-50%);z-index:99999;background:#16a34a;color:#fff;font-size:17px;font-weight:bold;padding:13px 30px;border:none;border-radius:10px;cursor:pointer;box-shadow:0 4px 16px rgba(0,0,0,.35);font-family:Tahoma,sans-serif';
            b.onclick = () => { window.__ok = true; b.remove(); };
            document.body.appendChild(b);
        }""")
    except Exception:
        pass

    step("⏳ کد OTP را وارد کنید — بعد از لاگین روی دکمه سبز بزنید")

    deadline = time.time() + 120
    while time.time() < deadline:
        time.sleep(1)
        try:
            if page.evaluate("() => !!window.__ok"):
                step("✅ لاگین تأیید شد")
                return True
            url = page.url
            if not any(p in url for p in ['/login', '/auth', '/otp', '/verify']):
                step(f"✅ لاگین موفق (URL): {url}")
                return True
        except Exception:
            pass

    step("❌ لاگین ناموفق")
    return False

PROVINCE_SLUGS = {
    "تهران": "tehran",
    "البرز": "alborz",
    "اصفهان": "isfahan",
    "فارس": "fars",
    "مازندران": "mazandaran",
    "خراسان رضوی": "razavi_khorasan",
    "آذربایجان شرقی": "azarbaijan_sharghi",
    "آذربایجان غربی": "azarbaijan_gharbi",
    "خوزستان": "khuzestan",
    "کرمان": "kerman",
    "همدان": "hamedan",
    "گیلان": "gilan",
    "گلستان": "golestan",
    "یزد": "yazd",
    "مرکزی": "markazi",
    "قم": "qom",
    "کرمانشاه": "kermanshah",
    "اردبیل": "ardebil",
    "هرمزگان": "hormozgan",
    "بوشهر": "bushehr",
    "سمنان": "semnan",
    "کردستان": "kordestan",
    "چهارمحال و بختیاری": "chaharmahal_bakhtiari",
    "لرستان": "lorestan",
    "خراسان شمالی": "north_khorasan",
    "سیستان و بلوچستان": "sistan_baluchestan",
    "خراسان جنوبی": "south_khorasan",
    "ایلام": "ilam",
    "کهگیلویه و بویراحمد": "kohkiluyeh_boyerahmad",
    "زنجان": "zanjan",
    "قزوین": "qazvin",
}

def _to_slug(text: str, kind: str = "auto") -> str:

    mapping = {

        "زنجان": "zanjan",
        "خرمدره": "khorramdarreh",
        "ابهر": "abhar",
        "خدابنده": "khodabandeh",
        "ماه‌نشان": "mahneshan",
        "ماهنشان": "mahneshan",
        "طارم": "tarom",

        "تهران": "tehran",
        "شهریار": "shahriar",
        "اسلامشهر": "eslamshahr",
        "شمیرانات": "shemiran",
        "شمیران": "shemiran",
        "ری": "rey",
        "رباط کریم": "robat_karim",
        "رباط‌کریم": "robat_karim",
        "قدس": "quds",
        "رودهن": "rudehen",
        "ورامین": "varamin",
        "پاکدشت": "pakdasht",
        "ملارد": "malard",
        "دماوند": "damavand",
        "لواسان": "lavasan",
        "پیشوا": "pishva",
        "فیروزکوه": "firuzkuh",

        "اصفهان": "isfahan",
        "کاشان": "kashan",
        "شاهین‌شهر": "shahin_shahr",
        "شاهین شهر": "shahin_shahr",
        "نجف‌آباد": "najafabad",
        "نجف آباد": "najafabad",
        "شهرضا": "shahreza",
        "خمینی‌شهر": "khomeyni_shahr",
        "خمینی شهر": "khomeyni_shahr",
        "مبارکه": "mobarakeh",
        "فلاورجان": "falavarjan",
        "گز": "gaz",
        "گلپایگان": "golpayegan",
        "برخوار و میمه": "borkhar_meymeh",
        "زرین‌شهر": "zarinshahr",
        "زرین شهر": "zarinshahr",
        "لنجان": "lenjan",
        "آران و بیدگل": "aran_bidgol",
        "تیران و کرون": "tiran_karvan",
        "نائین": "naein",
        "اردستان": "ardestan",
        "نطنز": "natanz",
        "داران": "daran",
        "خوانسار": "khansar",
        "فریدون‌شهر": "fereydun_shahr",
        "فریدون شهر": "fereydun_shahr",
        "فریدونشهر": "fereydun_shahr",
        "دیزیچه": "dizicheh",
        "خور بیابانک": "khour_biabanak",
        "خور و بیابانک": "khour_biabanak",
        "سمیرم": "semirom",

        "کرج": "karaj",
        "هشتگرد": "hashtgerd",
        "نظرآباد": "nazarabad",
        "ساوجبلاغ": "savojbolagh",

        "شیراز": "shiraz",
        "لارستان": "larestan",
        "کازرون": "kazerun",
        "لامرد": "lamerd",
        "آباده": "abadeh",
        "مرودشت": "marvdasht",
        "جهرم": "jahrom",
        "داراب": "darab",
        "فیروزآباد": "firuzabad",
        "گراش": "gerash",
        "نورآباد ممسنی": "nourabad_mamasani",
        "سپیدان": "sepidan",
        "اقلید": "eqlid",
        "ممسنی": "mamasani",
        "قیر و کارزین": "qir_karzin",
        "ارسنجان": "arsenjan",
        "استهبان": "estahban",
        "نی‌ریز": "neyriz",
        "نی ریز": "neyriz",
        "نیریز": "neyriz",
        "کوار": "kavar",
        "مهر": "mohr",
        "بوانات": "bavanat",
        "خنج": "khonj",
        "خرم‌بید": "khorrambid",
        "خرمبید": "khorrambid",
        "رستم": "rostam",

        "ساری": "sari",
        "بابل": "babol",
        "آمل": "amol",
        "قائمشهر": "qaemshahr",
        "تنکابن": "tonekabon",
        "چالوس": "chalus",
        "نوشهر": "nowshahr",
        "بابلسر": "babolsar",
        "رامسر": "ramsar",
        "نور": "nur",
        "محمودآباد": "mahmood%20abad",
        "محمود آباد": "mahmood%20abad",
        "بهشهر": "behshahr",
        "فریدون‌کنار": "fereydunkenar",
        "فریدون کنار": "fereydunkenar",
        "جویبار": "juybar",
        "نکا": "neka",
        "ساوادکوه": "savadkuh",
        "سوادکوه": "savadkuh",
        "نشتارود": "nashtarud",
        "گلوگاه": "galugah",
        "هادی‌شهر": "hadishahr",
        "هادی شهر": "hadishahr",

        "مشهد": "mashhad",
        "نیشابور": "neyshabur",
        "تربت حیدریه": "torbat_heydariyeh",
        "سبزوار": "sabzevar",
        "گناباد": "gonabad",
        "قوچان": "quchan",
        "تربت جام": "torbat_e_jam",
        "کاشمر": "kashmar",
        "طرقبه و شاندیز": "torghabeh_shandiz",
        "تایباد": "taybad",
        "خواف": "khaf",
        "سرخس": "sarakhs",
        "چناران": "chenaran",
        "فریمان": "fariman",
        "فیروزه": "firuzeh",
        "بردسکن": "bardaskan",
        "درگز": "dargaz",
        "مه‌ولات": "mahvelat",
        "مه ولات": "mahvelat",
        "کلات": "kalat",
        "بجستان": "bajestan",
        "جغتای": "joghatay",
        "خلیل‌آباد": "khalil_abad",
        "خلیل آباد": "khalil_abad",
        "تخت جلگه": "takht_e_jolgeh",
        "زاوه": "zaveh",

        "تبریز": "tabriz",
        "بناب": "bonab",
        "مراغه": "maragheh",
        "میانه": "mianeh",
        "شبستر": "shabestar",
        "مرند": "marand",
        "جلفا": "jolfa",
        "اهر": "ahar",
        "اسکو": "osku",
        "سراب": "sarab",
        "ملکان": "malekan",
        "آذرشهر": "azarshahr",
        "هشترود": "hashtrood",
        "چاراویماق": "charoymaq",
        "عجب‌شیر": "ajabshir",
        "عجب شیر": "ajabshir",
        "ورزقان": "varzeqan",
        "هریس": "heris",
        "بستان‌آباد": "bostan_abad",
        "بستان آباد": "bostan_abad",
        "کلیبر": "kaleybar",
        "مهربان": "mehraban",

        "ارومیه": "urmia",
        "بوکان": "bukan",
        "خوی": "khoy",
        "مهاباد": "mahabad",
        "ماکو": "maku",
        "میاندوآب": "miandoab",
        "سردشت": "sardasht",
        "پیرانشهر": "piranshahr",
        "شاهین‌دژ": "shahin_dej",
        "شاهین دژ": "shahin_dej",
        "تکاب": "takab",
        "اشنویه": "oshnavieh",
        "چالدران": "chaldoran",
        "چایپاره": "chaypareh",
        "نقده": "naqadeh",
        "سلماس": "salmas",
        "پلدشت": "poldasht",
        "شوط": "showt",

        "اهواز": "ahvaz",
        "ماهشهر": "mahshahr",
        "بندر ماهشهر": "mahshahr",
        "دزفول": "dezful",
        "بهبهان": "behbahan",
        "آبادان": "abadan",
        "مسجدسلیمان": "masjed_soleyman",
        "مسجد سلیمان": "masjed_soleyman",
        "امیدیه": "omidiyeh",
        "شوشتر": "shooshtar",
        "شوش": "shush",
        "رامهرمز": "ramhormoz",
        "ایذه": "izeh",
        "خرمشهر": "khorramshahr",
        "هندیجان": "hendijan",
        "لالی": "lali",
        "هفتکل": "haftkel",
        "اندیمشک": "andimeshk",
        "دشت آزادگان": "dashte_azadeghan",
        "باغ‌ملک": "baghmalek",
        "باغ ملک": "baghmalek",
        "باغملک": "baghmalek",
        "شادگان": "shadegan",

        "کرمان": "kerman",
        "سیرجان": "sirjan",
        "رفسنجان": "rafsanjan",
        "شهربابک": "shahrbabak",
        "جیرفت": "jiroft",
        "بم": "bam",
        "انار": "anar",
        "بافت": "baft",
        "زرند": "zarand",
        "بردسیر": "bardsir",
        "عنبرآباد": "anbarabad",
        "فهرج": "fahraj",
        "راور": "ravar",
        "رابر": "rabor",
        "منوجان": "manooan",

        "همدان": "hamedan",
        "ملایر": "malayer",
        "نهاوند": "nahavand",
        "رزن": "razan",
        "تویسرکان": "tuyserkan",
        "کبودراهنگ": "kabudrahang",
        "بهار": "bahar",

        "رشت": "rasht",
        "لاهیجان": "lahijan",
        "بندرانزلی": "bandar_anzali",
        "بندر انزلی": "bandar_anzali",
        "انزلی": "bandar_anzali",
        "رودسر": "rudsar",
        "تالش": "talesh",
        "آستارا": "astara",
        "لنگرود": "langarud",
        "ماسال": "masal",
        "آستانه اشرفیه": "astaneh_ashrafiyeh",
        "صومعه‌سرا": "someh_sara",
        "صومعه سرا": "someh_sara",
        "فومن": "fuman",
        "رودبار": "rudbar",
        "رضوانشهر": "rezvanshahr",
        "املش": "amlash",
        "شفت": "shaft",

        "گرگان": "gorgan",
        "گنبد کاووس": "gonbad_kavus",
        "گنبدکاووس": "gonbad_kavus",
        "علی‌آباد": "aliabad",
        "علی آباد": "aliabad",
        "بندر ترکمن": "bandar_torkaman",
        "بندرترکمن": "bandar_torkaman",
        "رامیان": "ramian",
        "کلاله": "kalaleh",
        "بندر گز": "bandar_gaz",
        "بندرگز": "bandar_gaz",
        "آق‌قلا": "aq_qala",
        "آق قلا": "aq_qala",
        "آزادشهر": "azadshahr",
        "مینودشت": "minudasht",
        "گالیکش": "galikesh",
        "ترکمن": "torkaman",
        "کردکوی": "kordkuy",
        "گمیشان": "gomishan",

        "یزد": "yazd",
        "اردکان": "ardakan",
        "میبد": "meybod",
        "طبس": "tabas",
        "ابرکوه": "abarkooh",
        "مهریز": "mehriz",
        "بافق": "bafgh",
        "خاتم": "khatam",

        "اراک": "arak",
        "ساوه": "saveh",
        "دلیجان": "delijan",
        "خمین": "khomein",
        "محلات": "mahalat",
        "زرندیه": "zarandieh",
        "شازند": "shazand",
        "آشتیان": "ashtian",
        "فراهان": "farahan",
        "تفرش": "tafresh",
        "کمیجان": "komijan",
        "خنداب": "khondab",

        "قم": "qom",

        "کرمانشاه": "kermanshah",
        "اسلام‌آباد غرب": "eslamabad_gharb",
        "اسلام آباد غرب": "eslamabad_gharb",
        "صحنه": "sahneh",
        "جوانرود": "javanrud",
        "کنگاور": "kangavar",
        "روانسر": "ravansar",
        "سنقر": "sonqor",
        "گیلانغرب": "gilan_gharb",
        "گیلان غرب": "gilan_gharb",
        "سرپل ذهاب": "sarpol_zahab",
        "قصرشیرین": "qasr_shirin",
        "قصر شیرین": "qasr_shirin",
        "پاوه": "paveh",
        "ثلاث باباجانی": "salas_babajani",
        "دالاهو": "dalahoo",
        "هرسین": "harsin",

        "اردبیل": "ardabil",
        "پارس‌آباد": "parsabad",
        "پارس آباد": "parsabad",
        "مشگین‌شهر": "meshgin_shahr",
        "مشگین شهر": "meshgin_shahr",
        "گرمی": "germi_mughan",
        "گرمی مغان": "germi_mughan",
        "خلخال": "khalkhal",
        "بیله‌سوار": "bileh_savar",
        "بیله سوار": "bileh_savar",
        "نمین": "namin",

        "بندرعباس": "bandar_abbas",
        "بندر عباس": "bandar_abbas",
        "قشم": "qeshm",
        "بستک": "bastak",
        "کیش": "kish",
        "بندرلنگه": "bandar_lengeh",
        "بندر لنگه": "bandar_lengeh",
        "میناب": "minab",
        "ابوموسی": "abumusa",
        "خمیر": "khamir",

        "بوشهر": "bushehr",
        "جم": "jam",
        "کنگان": "kangan",
        "گناوه": "ganaveh",
        "دشتستان": "dashtestan",
        "دشتی": "dashti",
        "دیر": "dayyer",
        "دیلم": "deylam",
        "تنگستان": "tangestan",

        "سمنان": "semnan",
        "شاهرود": "shahroud",
        "گرمسار": "garmsar",
        "دامغان": "damghan",
        "مهدی‌شهر": "mahdi_shahr",
        "مهدی شهر": "mahdi_shahr",
        "سرخه": "sorkheh",

        "سنندج": "sanandaj",
        "بانه": "baneh",
        "مریوان": "mariwan",
        "سقز": "saqqez",
        "بیجار": "bijar",
        "قروه": "qorveh",
        "دیواندره": "divandarreh",
        "دهگلان": "dehgolan",

        "شهرکرد": "shahrekord",
        "لردگان": "lordegan",
        "بروجن": "boroujen",
        "فارسان": "farsan",
        "کوهرنگ": "koohrang",
        "کیار": "kiar",
        "اردل": "ardal",

        "خرم‌آباد": "khorramabad",
        "خرم آباد": "khorramabad",
        "بروجرد": "borujerd",
        "کوهدشت": "kuhdasht",
        "الیگودرز": "aligudarz",
        "پلدختر": "pol_dokhtar",
        "پل دختر": "pol_dokhtar",
        "نورآباد": "nurabad",
        "دورود": "dorud",
        "ازنا": "azna",
        "دوره": "dowreh",
        "سلسله": "selseleh",
        "الشتر": "aleshtar",

        "بجنورد": "bojnurd",
        "اسفراین": "esfarayen",
        "شیروان": "shirvan",
        "مانه و سملقان": "maneh_va_samalqan",
        "جاجرم": "jajarm",
        "گرمه": "garmeh",

        "زاهدان": "zahedan",
        "ایرانشهر": "iranshahr",
        "چابهار": "chabahar",
        "سراوان": "saravan",
        "دلگان": "delgan",
        "خاش": "khash",
        "زابل": "zabol",
        "زهک": "zahak",
        "سرباز": "sarbaz",
        "نیکشهر": "nikshahr",

        "بیرجند": "birjand",
        "قائنات": "ghayenat",
        "قاین": "ghayenat",
        "سربیشه": "sarbisheh",
        "سرایان": "sarayan",
        "فردوس": "ferdows",
        "نهبندان": "nehbandan",
        "بشرویه": "boshrouyeh",

        "ایلام": "ilam",
        "شیروان چرداول": "shirvan_chardavol",
        "شیروان و چرداول": "shirvan_chardavol",
        "دهلران": "dehloran",
        "مهران": "mehran",

        "یاسوج": "yasuj",
        "گچساران": "gachsaran",
        "کهگیلویه": "kohgiluyeh",
        "بویراحمد": "boyer_ahmad",
        "دنا": "dena",
        "بهمئی": "bahmai",
        "چرام": "choram",

        "قزوین": "qazvin",
        "آبیک": "abyek",
        "البرز قزوین": "alborz",
        "تاکستان": "takestan",
        "بوئین‌زهرا": "buin_zahra",
    }

    text = (text or "").strip()
    if kind == "province":
        return PROVINCE_SLUGS.get(text, "")
    if kind == "city":
        return mapping.get(text, "")

    return PROVINCE_SLUGS.get(text) or mapping.get(text, "")

def _build_search_url(province: str = "", city: str = "", page_num: int = 1) -> str:

    province_slug = _to_slug(province, kind="province")
    city_slug = _to_slug(city, kind="city")
    print("province_slug =", province_slug)
    print("city_slug =", city_slug)

    if province_slug and city_slug:
        base_path = f"/car/all/{province_slug}-{city_slug}"
    elif province_slug:
        base_path = f"/car/all/{province_slug}"
    else:
        base_path = "/car"

    page_param = f"?page={page_num}" if page_num > 1 else ""
    return f"{BAMA_BASE}{base_path}{page_param}"

_ADDRESS_SPAN_CLASSES = [
    "inline-block", "text-right", "text-xs", "leading-4", "font-normal", "w-full", "truncate",
]

_ADDRESS_HINT_WORDS = [
    "خیابان", "بلوار", "میدان", "کوچه", "پلاک", "جاده", "شهرک", "منطقه",
    "نبش", "روبروی", "روبه‌روی", "اتوبان", "بزرگراه",
    "طبقه", "واحد", "جنب", "نرسیده", "پاساژ", "مجتمع", "برج", "فلکه",
    "کوی",
]

_ADDRESS_BLACKLIST_PHRASES = [
    "خرید خودرو", "ثبت آگهی خودرو", "قیمت روز خودرو", "تخمین قیمت خودرو",
    "مقایسه و مشخصات فنی", "اخبار خودرو", "گوش‌به‌زنگ خودرو", "ثبت نام نمایشگاه خودرو",
    "نمایشگاه‌های خودرو", "سرویس پیامکی قیمت", "شرایط فروش خودروسازها",

    "توضیحات",
]

_VEHICLE_SPEC_WORDS = [
    "کارکرد", "سیلندر", "لیتر", "گیربکس", "دنده", "توربو", "اتوماتیک",
    "دوگانه سوز", "صفر کیلومتر", "کیلومتر",
]

def _clean_inner_text(raw: str) -> str:

    text = re.sub(r'<!--.*?-->', '', raw, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', '', text)
    return re.sub(r'\s+', ' ', text).strip()

def _is_invalid_address_candidate(text: str) -> bool:

    if any(p in text for p in _ADDRESS_BLACKLIST_PHRASES):
        return True
    if any(w in text for w in _VEHICLE_SPEC_WORDS):
        return True

    words = text.split()
    if words:
        counts = Counter(words)
        if counts.most_common(1)[0][1] >= 4:
            return True
    return False

def _looks_like_address(text: str) -> bool:
    
    if not text or len(text) < 6:
        return False
    if re.fullmatch(r"[\d\s\-+()]+", text):
        return False
    if _is_invalid_address_candidate(text):
        return False
    return any(w in text for w in _ADDRESS_HINT_WORDS)

def _extract_dealer_address(html: str) -> str:

    anchor = html.find("authenticate.png")
    if anchor == -1:
        anchor = html.find("فعالیت مداوم در باما")

    method1_candidates = []
    for m in re.finditer(r'<span\s+class="([^"]+)"[^>]*>(.*?)</span>', html, re.DOTALL):
        classes = m.group(1)
        if all(c in classes for c in _ADDRESS_SPAN_CLASSES):
            text = _clean_inner_text(m.group(2))
            if text and 4 <= len(text) <= 300 and not _is_invalid_address_candidate(text):
                method1_candidates.append((m.start(), text))
    if method1_candidates:
        if anchor != -1:
            method1_candidates.sort(key=lambda t: abs(t[0] - anchor))
        return method1_candidates[0][1]

    if anchor == -1:
        window = html
    else:
        window = html[max(0, anchor - 1500): anchor + 1500]

    candidates = []
    for m in re.finditer(r'<(span|div)\s+class="([^"]*)"[^>]*>(.*?)</\1>', window, re.DOTALL):
        classes = m.group(2)
        text = _clean_inner_text(m.group(3))
        if "truncate" in classes and 4 <= len(text) <= 300 and _looks_like_address(text):
            candidates.append(text)
    if candidates:
        return max(candidates, key=len)

    for m in re.finditer(r'<(span|div)[^>]*>(.*?)</\1>', window, re.DOTALL):
        text = _clean_inner_text(m.group(2))
        if 6 <= len(text) <= 300 and _looks_like_address(text):
            return text

    m = re.search(
        r'<span[^>]*>(.*?)</span>\s*<span[^>]*>(.*?)</span>[\s\S]{0,600}?authenticate\.png',
        html,
        re.DOTALL,
    )
    if m:
        text = _clean_inner_text(m.group(2))
        if 4 <= len(text) <= 200:
            return text

    return ""

def _get_seller_info(page, debug_steps: list) -> Dict:

    def step(msg):
        log(msg)
        debug_steps.append(msg)

    try:
        page.wait_for_load_state("networkidle", timeout=4000)
    except Exception:
        pass
    try:
        page.wait_for_timeout(500)
    except Exception:
        pass

    try:
        html = page.content()
    except Exception as e:
        step(f"⚠️ نوع فروشنده: نتوانستم HTML صفحه را بخوانم ({e}) — پیش‌فرض: شخصی")
        return {"seller_type": "personal", "address": ""}

    is_dealer = ("فعالیت مداوم در باما" in html) or ("authenticate.png" in html)
    matched_by = "نشان تاییدشده" if is_dealer else ""

    if not is_dealer:
        if re.search(r'href=["\'](?:https?://(?:www\.)?bama\.ir)?/dealer/\d+', html):
            is_dealer = True
            matched_by = "لینک /dealer/"

    address = ""
    if is_dealer:
        address = _extract_dealer_address(html)
        if not address:

            try:
                os.makedirs("output", exist_ok=True)
                dbg_path = os.path.join("output", f"bama_debug_no_address_{int(time.time())}.html")
                with open(dbg_path, "w", encoding="utf-8") as f:
                    f.write(html)
                step(f"⚠️ آدرس نمایشگاه پیدا نشد — HTML صفحه برای بررسی ذخیره شد: {dbg_path}")
            except Exception:
                pass

    seller_type = "dealer" if is_dealer else "personal"
    extra = f" | تشخیص با: {matched_by}" if matched_by else ""
    extra += f" | آدرس: {address[:60]}" if address else ""
    step(f"🔍 نوع فروشنده: {'🏢 نمایشگاه' if is_dealer else '👤 شخصی'}{extra}")

    return {"seller_type": seller_type, "address": address}

def _get_ad_links(page) -> List[str]:
    links = []
    try:
        for el in page.locator("a[href*='/car/']").all():
            href = el.get_attribute("href") or ""
            if re.search(r'/car/[a-zA-Z0-9\-%]+-\d+/?$', href):
                full = (href if href.startswith("http") else BAMA_BASE + href).split('?')[0]
                if full not in links:
                    links.append(full)
    except Exception:
        pass
    return links

def _get_phone_from_ad(page, ad_url: str, debug_steps: list) -> Optional[str]:
    def step(msg):
        log(msg)
        debug_steps.append(msg)

    captured = []

    def on_response(response):
        if not captured and response.status == 200:
            if response.request.resource_type in ("xhr", "fetch", "other"):
                try:
                    phones = extract_phones(json.dumps(response.json(), ensure_ascii=False))
                    if phones:
                        captured.append(phones[0])
                        step(f"📡 API: {phones[0]} [{response.url[:60]}]")
                except Exception:
                    pass

    try:
        page.goto(ad_url, timeout=20000)
        time.sleep(random.uniform(0.7, 1.3))

        if "/login" in page.url or "/auth" in page.url:
            step("⚠️ session منقضی — صفحه لاگین باز شد")
            return None

        pre_phones = set()
        for el in page.locator("a[href^='tel:']").all():
            pre_phones.update(extract_phones((el.get_attribute("href") or "").replace("tel:", "")))

        page.on("response", on_response)

        clicked = False
        for sel in [
            "button:has-text('نمایش شماره')", "button:has-text('شماره فروشنده')",
            "button:has-text('نمایش تلفن')", "button:has-text('تماس با فروشنده')",
            "a:has-text('نمایش شماره')", "[class*='showPhone']", "[class*='ShowPhone']",
            "[class*='show-phone']", "[class*='ContactPhone']", "[data-testid*='phone']",
        ]:
            try:
                btn = page.locator(sel).first
                if btn.count() > 0 and btn.is_visible(timeout=1500):
                    btn.click(timeout=5000)
                    clicked = True
                    step(f"دکمه: {sel}")
                    break
            except Exception:
                continue

        if not clicked:
            page.remove_listener("response", on_response)
            return None

        t = time.time()
        while not captured and time.time() - t < 5:
            time.sleep(0.2)

        page.remove_listener("response", on_response)

        if captured:
            return captured[0]

        time.sleep(0.5)
        for el in page.locator("a[href^='tel:']").all():
            try:
                phs = extract_phones((el.get_attribute("href") or "").replace("tel:", ""))
                new = [p for p in phs if p not in pre_phones]
                if new:
                    step(f"✅ tel: {new[0]}")
                    return new[0]
                if phs:
                    step(f"✅ tel: {phs[0]}")
                    return phs[0]
            except Exception:
                continue

        for sel in ["[role='dialog'] a[href^='tel:']", "[class*='phoneNumber']",
                    "[class*='PhoneNumber']", "[class*='sellerPhone']", "[class*='phone-number']"]:
            try:
                for el in page.locator(sel).all():
                    href = el.get_attribute("href") or ""
                    if href.startswith("tel:"):
                        phs = extract_phones(href.replace("tel:", ""))
                        if phs:
                            step(f"✅ DOM: {phs[0]}")
                            return phs[0]
                    txt = el.inner_text(timeout=800)
                    phs = extract_phones(txt)
                    if phs:
                        step(f"✅ DOM: {phs[0]}")
                        return phs[0]
            except Exception:
                continue

        try:
            found = page.evaluate("() => { const m = document.body.innerText.match(/09[0-9]{9}/g); return m ? [...new Set(m)] : []; }")
            if found:
                step(f"✅ JS: {found[0]}")
                return found[0]
        except Exception:
            pass

        step(f"⚠️ شماره پیدا نشد")
        return None

    except PWTimeout:
        try: page.remove_listener("response", on_response)
        except Exception: pass
        return None
    except Exception as e:
        try: page.remove_listener("response", on_response)
        except Exception: pass
        step(f"خطا: {e}")
        return None

def scrape_bama(
    mobile: str = DEFAULT_MOBILE,
    province: str = "",
    city: str = "",
    max_count: int = 50,
    ad_type: str = "",
    otp_callback=None,
    progress_callback=None,
) -> Dict:

    if not PLAYWRIGHT_OK:
        return {"results": [], "total_found": 0, "requested": max_count,
                "error": "pip install playwright && playwright install chromium", "debug": []}

    if not mobile or len(mobile) < 10:
        mobile = DEFAULT_MOBILE

    debug_steps = []
    results = []
    total_found = 0

    def step(msg):
        log(msg)
        debug_steps.append(msg)

    ad_type_label = {"personal": "فقط شخصی", "dealer": "فقط نمایشگاه"}.get(ad_type, "همه")
    step(f"شروع | استان: {province or 'همه'} | شهر: {city or 'همه'} | تعداد: {max_count} | نوع آگهی: {ad_type_label}")

    try:
        with sync_playwright() as pw:
            ctx, has_session = _launch(pw)

            if ctx.pages:
                page = ctx.pages[0]
            else:
                page = ctx.new_page()

            ad_page = ctx.new_page()

            try:
                if not _do_login_if_needed(page, mobile, has_session, debug_steps):
                    return {"results": [], "total_found": 0, "requested": max_count,
                            "error": "لاگین ناموفق", "debug": debug_steps}

                step("شروع پیمایش آگهی‌ها (اسکرول)...")
                visited = set()
                seen_on_list = set()  

                list_url = _build_search_url(province=province, city=city, page_num=1)
                step(f"باز کردن لیست: {list_url}")
                page.goto(list_url, timeout=20000)
                try:
                    page.wait_for_selector("a[href*='/car/']", timeout=8000)
                except PWTimeout:
                    pass
                time.sleep(random.uniform(0.8, 1.4))

                no_new_streak = 0
                scroll_attempts = 0
                MAX_NO_NEW_STREAK = 6   
                MAX_SCROLL_ATTEMPTS = 400  

                while len(results) < max_count and scroll_attempts < MAX_SCROLL_ATTEMPTS:
                    all_links = _get_ad_links(page)
                    new_links = [l for l in all_links if l not in seen_on_list]

                    if not new_links:
                        no_new_streak += 1
                        step(f"اسکرول {scroll_attempts + 1}: آگهی جدیدی لود نشد ({no_new_streak}/{MAX_NO_NEW_STREAK})")
                        if no_new_streak >= MAX_NO_NEW_STREAK:
                            step("پایان لیست — دیگر آگهی جدیدی با اسکرول لود نشد")
                            break

                        try:
                            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        except Exception:
                            pass
                        page.wait_for_timeout(int(random.uniform(1200, 2000)))
                        scroll_attempts += 1
                        continue

                    no_new_streak = 0
                    seen_on_list.update(new_links)
                    total_found += len(new_links)
                    step(f"اسکرول {scroll_attempts + 1}: {len(new_links)} آگهی جدید (مجموع دیده‌شده: {len(seen_on_list)})")

                    for ad_url in new_links:
                        if len(results) >= max_count: break
                        visited.add(ad_url)
                        phone = _get_phone_from_ad(ad_page, ad_url, debug_steps)
                        if phone:
                            info = _get_seller_info(ad_page, debug_steps)
                            seller_type = info["seller_type"]
                            if ad_type and seller_type != ad_type:
                                step(f"⏭️ رد شد (نوع {('نمایشگاه' if seller_type == 'dealer' else 'شخصی')} مطابق فیلتر نیست)")
                            else:
                                try: title = ad_page.title().replace(" - بامااتومبیل", "").strip()
                                except Exception: title = "آگهی باما"
                                address = info["address"] or city
                                results.append({
                                    "phone": phone, "name": title[:100],
                                    "address": address, "city": city or "نامشخص",
                                    "source": "باما", "category": "خودرو",
                                    "seller_type": seller_type,
                                })
                                step(f"✅ [{len(results)}/{max_count}] {phone} ({'نمایشگاه' if seller_type == 'dealer' else 'شخصی'})")
                        if progress_callback:
                            progress_callback(len(results), max_count)
                        time.sleep(random.uniform(0.8, 1.4))

                    if len(results) >= max_count:
                        break

                    try:
                        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    except Exception:
                        pass
                    page.wait_for_timeout(int(random.uniform(1000, 1600)))
                    scroll_attempts += 1

            except Exception as e:
                step(f"خطا: {e}")
                return {"results": results[:max_count], "total_found": total_found,
                        "requested": max_count, "error": str(e), "debug": debug_steps}
            finally:
                try: ctx.close()
                except Exception: pass

    except Exception as e:
        step(f"خطای راه‌اندازی: {e}")
        return {"results": [], "total_found": 0, "requested": max_count,
                "error": str(e), "debug": debug_steps}

    step(f"پایان: {len(results)} شماره از {total_found} آگهی")
    return {"results": results[:max_count], "total_found": total_found,
            "requested": max_count, "error": None, "debug": debug_steps}
