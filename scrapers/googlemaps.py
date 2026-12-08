

import re
import time
import random
import os
from typing import List, Dict, Optional

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
    PLAYWRIGHT_OK = True
except ImportError:
    PLAYWRIGHT_OK = False

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium-browser",
    "/usr/bin/chromium",
]

MAX_PHONES_PER_PLACE = 2

def log(msg: str):
    print(f"[GoogleMaps] {msg}", flush=True)

def extract_phones(text: str) -> List[str]:
    if not text:
        return []
    patterns = [
        r'09[0-9]{9}',
        r'\+989[0-9]{9}',
        r'0[1-9][0-9]{9,10}',
    ]
    clean = text.replace(' ', '').replace('-', '').replace('\u200c', '').replace('\u200f', '')

    fa_digits = "۰۱۲۳۴۵۶۷۸۹"
    ar_digits = "٠١٢٣٤٥٦٧٨٩"
    for i, d in enumerate(fa_digits):
        clean = clean.replace(d, str(i))
    for i, d in enumerate(ar_digits):
        clean = clean.replace(d, str(i))

    phones = []
    for p in patterns:
        phones.extend(re.findall(p, clean))

    result = []
    seen = set()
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

PLUS_CODE_RE = re.compile(r'\b[23456789CFGHJMPQRVWX]{4,7}\+[23456789CFGHJMPQRVWX]{2,3}\b')

def clean_address(addr: str) -> str:
    if not addr:
        return ""
    addr = PLUS_CODE_RE.sub('', addr)

    addr = re.sub(r'^[^،]{0,30}·\s*·?\s*', '', addr)
    addr = addr.replace(',', '،')

    for _ in range(3):
        addr = re.sub(r'،\s*،+', '،', addr)
        addr = re.sub(r'\s+،', '،', addr)
    addr = re.sub(r'،\s*$', '', addr)
    addr = re.sub(r'^[،\s]+', '', addr)
    addr = re.sub(r'[ \t]+', ' ', addr)
    return addr.strip()

def extract_address(page) -> str:

    try:
        btn = page.locator("button[data-item-id='address']").first
        if btn.count() > 0:
            txt = btn.get_attribute("aria-label") or btn.inner_text()
            if txt:
                txt = txt.replace("آدرس:", "").replace("Address:", "").strip()
                txt = clean_address(txt)
                if len(txt) > 4:
                    return txt
    except Exception:
        pass

    try:
        for sel in ["button[aria-label*='آدرس']", "button[aria-label*='Address']"]:
            els = page.locator(sel).all()
            for el in els:
                txt = el.get_attribute("aria-label") or ""
                txt = txt.replace("آدرس:", "").replace("Address:", "").strip()
                txt = clean_address(txt)
                if len(txt) > 4:
                    return txt
    except Exception:
        pass

    try:
        panel_text = page.locator("div[role='main']").first.inner_text(timeout=3000)
        lines = [l.strip() for l in panel_text.split('\n') if l.strip()]
        keywords = ['خیابان', 'بلوار', 'کوچه', 'میدان', 'بزرگراه', 'پلاک',
                    'Avenue', 'Street', 'St ', 'Blvd', 'Road', 'Rd ']
        for line in lines:
            if any(kw in line for kw in keywords) and 8 < len(line) < 150:
                return clean_address(line)
    except Exception:
        pass

    return ""

def get_browser(pw):
    launch_opts = dict(
        headless=True,
        args=[
            "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu",
            "--disable-blink-features=AutomationControlled",
            "--lang=fa-IR",
        ]
    )
    for path in CHROME_PATHS:
        if os.path.exists(path):
            launch_opts["executable_path"] = path
            log(f"استفاده از مرورگر سیستم: {path}")
            break
    try:
        return pw.chromium.launch(**launch_opts)
    except Exception as e:
        log(f"لانچ با مسیر سفارشی شکست خورد ({e}) — تلاش با Chromium داخلی Playwright")
        launch_opts.pop("executable_path", None)
        return pw.chromium.launch(**launch_opts)

def accept_cookies(page):
    for sel in [
        "button[aria-label*='Accept']",
        "button[aria-label*='موافقم']",
        "button[aria-label*='پذیرفتن']",
        "form[action*='consent'] button",
        "#L2AGLb",
    ]:
        try:
            btn = page.locator(sel)
            if btn.count() > 0:
                btn.first.click(timeout=2000)
                time.sleep(1)
                log("دیالوگ کوکی/رضایت بسته شد")
                return
        except Exception:
            continue

def scrape_google_maps(
    category: str,
    city: str,
    max_count: int = 50,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius_km: Optional[float] = None,
    progress_callback=None,
) -> Dict:

    debug_steps = []

    def step(msg):
        debug_steps.append(msg)
        log(msg)

    if not PLAYWRIGHT_OK:
        return {
            "results": [], "total_found": 0, "requested": max_count,
            "error": "کتابخانه Playwright نصب نیست. دستور را اجرا کنید: "
                     "pip install playwright && playwright install chromium",
            "debug": debug_steps,
        }

    results = []
    total_listings_found = 0
    listings_with_no_phone = 0
    visited = set()

    if lat is not None and lng is not None:
        query = f"{category} {city}"
        zoom = 13 if not radius_km else max(10, min(16, int(14 - radius_km / 5)))
        search_url = (f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
                      f"/@{lat},{lng},{zoom}z?hl=fa")
        step(f"جست‌وجو بر اساس مختصات نقشه: ({lat:.4f}, {lng:.4f}) zoom={zoom}")
    else:
        query = f"{category} {city} ایران"
        search_url = "https://www.google.com/maps/search/" + query.replace(' ', '+') + "?hl=fa"
        step(f"جست‌وجو بر اساس نام شهر: «{query}»")

    try:
        with sync_playwright() as pw:
            try:
                browser = get_browser(pw)
            except Exception as e:
                step(f"خطا در راه‌اندازی مرورگر Chromium: {e}")
                return {
                    "results": [], "total_found": 0, "requested": max_count,
                    "error": f"مرورگر Chromium اجرا نشد. مطمئن شوید دستور "
                             f"'playwright install chromium' را اجرا کرده‌اید. جزئیات: {e}",
                    "debug": debug_steps,
                }

            context = browser.new_context(
                locale="fa-IR",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                viewport={"width": 1366, "height": 860},
                extra_http_headers={"Accept-Language": "fa-IR,fa;q=0.9,en;q=0.3"},
            )
            page = context.new_page()

            try:
                step(f"در حال باز کردن: {search_url}")
                resp = page.goto(search_url, timeout=40000, wait_until="domcontentloaded")
                if resp is not None and resp.status >= 400:
                    step(f"خطای HTTP {resp.status} هنگام بارگذاری گوگل مپ")
                    return {
                        "results": [], "total_found": 0, "requested": max_count,
                        "error": f"گوگل مپ با خطای HTTP {resp.status} پاسخ داد. "
                                 f"ممکن است دسترسی اینترنت یا فیلترشکن مشکل داشته باشد.",
                        "debug": debug_steps,
                    }
                time.sleep(2.5)
                accept_cookies(page)

                found_feed = False
                try:
                    page.wait_for_selector("div[role='feed'], a[href*='/maps/place/']",
                                            timeout=15000)
                    found_feed = True
                    step("فهرست نتایج گوگل مپ بارگذاری شد")
                except PWTimeout:
                    step("هیچ فهرست نتایجی در ۱۵ ثانیه ظاهر نشد")

                if not found_feed:
                    try:
                        body_text = page.locator("body").inner_text(timeout=3000)
                    except Exception:
                        body_text = ""
                    no_result_markers = ["پیدا نشد", "No results found", "نتیجه‌ای یافت نشد"]
                    if any(m in body_text for m in no_result_markers):
                        step("گوگل مپ صراحتاً اعلام کرد نتیجه‌ای برای این جست‌وجو وجود ندارد")
                    return {
                        "results": [], "total_found": 0, "requested": max_count,
                        "error": None,
                        "debug": debug_steps,
                    }

                if "/maps/place/" in page.url and "/maps/search/" not in page.url:
                    step("گوگل مستقیماً به صفحه‌ی یک مکان منتقل شد (نتیجه‌ی تکی)")
                    total_listings_found = 1
                    name = category
                    try:
                        h1 = page.locator("h1").first
                        if h1.count() > 0:
                            name = h1.inner_text(timeout=2000) or category
                    except Exception:
                        pass
                    phones = _extract_phones_from_panel(page)
                    address = extract_address(page)
                    if not phones:
                        listings_with_no_phone += 1
                    for ph in phones[:MAX_PHONES_PER_PLACE][:max_count]:
                        results.append({
                            "phone": ph, "name": name[:100], "address": address,
                            "city": city, "source": "گوگل‌مپ", "category": category,
                        })
                    if progress_callback:
                        progress_callback(len(results), max_count)
                    step(f"پایان (نتیجه‌ی تکی): {len(results)} شماره")
                    return {
                        "results": results[:max_count],
                        "total_found": total_listings_found,
                        "requested": max_count,
                        "error": None,
                        "debug": debug_steps,
                    }

                scroll_count = 0
                no_new_count = 0
                max_scrolls = 40

                while len(results) < max_count and scroll_count < max_scrolls:
                    listings = page.locator("a[href*='/maps/place/']").all()
                    new_found = 0

                    for listing in listings:
                        if len(results) >= max_count:
                            break
                        try:
                            href = listing.get_attribute("href") or ""
                            if not href or href in visited:
                                continue
                            visited.add(href)
                            total_listings_found += 1
                            new_found += 1

                            name = (listing.get_attribute("aria-label") or "").strip()
                            if not name:
                                try:
                                    name = listing.inner_text(timeout=1000)[:80].strip()
                                except Exception:
                                    name = ""
                            if not name:
                                name = category

                            try:
                                listing.click(timeout=5000)
                            except Exception as e:
                                step(f"کلیک روی آیتم #{total_listings_found} شکست خورد: {e}")
                                continue
                            time.sleep(random.uniform(1.4, 2.2))

                            phones = _extract_phones_from_panel(page)
                            if not phones:
                                listings_with_no_phone += 1

                            address = extract_address(page)

                            for ph in phones[:MAX_PHONES_PER_PLACE]:
                                if len(results) >= max_count:
                                    break
                                results.append({
                                    "phone": ph,
                                    "name": name[:100],
                                    "address": address,
                                    "city": city,
                                    "source": "گوگل‌مپ",
                                    "category": category,
                                })

                            if progress_callback:
                                progress_callback(len(results), max_count)

                            time.sleep(random.uniform(0.6, 1.2))

                        except PWTimeout:
                            continue
                        except Exception as e:
                            step(f"خطای غیرمنتظره روی یک آیتم: {e}")
                            continue

                    if new_found == 0:
                        no_new_count += 1
                        step(f"اسکرول #{scroll_count}: آیتم جدیدی پیدا نشد ({no_new_count}/3)")
                        if no_new_count >= 3:
                            step("به انتهای فهرست نتایج رسیدیم")
                            break
                    else:
                        no_new_count = 0
                        step(f"اسکرول #{scroll_count}: {new_found} آیتم جدید "
                             f"(مجموع شماره‌ها تاکنون: {len(results)})")

                    try:
                        feed = page.locator("div[role='feed']").first
                        feed.evaluate("el => el.scrollTop += 1600")
                    except Exception:
                        try:
                            page.evaluate("window.scrollBy(0, 1200)")
                        except Exception:
                            pass

                    time.sleep(1.3)
                    scroll_count += 1

            except PWTimeout as e:
                step(f"Timeout کلی هنگام بارگذاری گوگل مپ: {e}")
                return {
                    "results": results[:max_count], "total_found": total_listings_found,
                    "requested": max_count,
                    "error": "گوگل مپ در زمان مناسب پاسخ نداد (timeout). اتصال اینترنت را بررسی کنید.",
                    "debug": debug_steps,
                }
            except Exception as e:
                step(f"خطای غیرمنتظره: {e}")
                return {
                    "results": results[:max_count], "total_found": total_listings_found,
                    "requested": max_count,
                    "error": f"خطای غیرمنتظره: {e}",
                    "debug": debug_steps,
                }
            finally:
                try:
                    browser.close()
                except Exception:
                    pass

    except Exception as e:
        step(f"خطای راه‌اندازی Playwright: {e}")
        return {
            "results": [], "total_found": 0, "requested": max_count,
            "error": f"خطای راه‌اندازی Playwright: {e}",
            "debug": debug_steps,
        }

    if total_listings_found and not results:
        step(f"{total_listings_found} مکان پیدا شد اما هیچ‌کدام شماره تلفن ثبت‌شده در گوگل مپ نداشتند "
             f"({listings_with_no_phone} مورد بدون شماره)")

    step(f"پایان: {len(results)} شماره از {total_listings_found} مکان استخراج شد")

    return {
        "results": results[:max_count],
        "total_found": total_listings_found,
        "requested": max_count,
        "error": None,
        "debug": debug_steps,
    }

def _extract_phones_from_panel(page) -> List[str]:
    
    phones = []

    try:
        els = page.locator("button[data-item-id^='phone']").all()
        for el in els:
            txt = el.get_attribute("aria-label") or ""
            if not txt:
                try:
                    txt = el.inner_text(timeout=1000)
                except Exception:
                    txt = ""
            phones += extract_phones(txt)
    except Exception:
        pass

    if not phones:
        try:
            els = page.locator("a[href^='tel:']").all()
            for el in els:
                href = el.get_attribute("href") or ""
                phones += extract_phones(href.replace("tel:", ""))
        except Exception:
            pass

    if not phones:
        try:
            for sel in ["button[aria-label*='تلفن']", "button[aria-label*='Phone']",
                        "button[aria-label*='phone']"]:
                for el in page.locator(sel).all():
                    txt = el.get_attribute("aria-label") or ""
                    phones += extract_phones(txt)
        except Exception:
            pass

    if not phones:
        try:
            panel = page.locator("div[role='main']").first
            phones = extract_phones(panel.inner_text(timeout=3000))
        except Exception:
            pass

    seen = set()
    unique = []
    for p in phones:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique
