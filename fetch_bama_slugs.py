

import json, re, time, sys, os
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("pip install playwright")
    sys.exit(1)

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Users\Administrator\AppData\Local\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]

OUTPUT_JSON = Path(__file__).parent / "bama_slugs.json"
BAMA_PY     = Path(__file__).parent / "scrapers" / "bama.py"

def find_chrome():
    for p in CHROME_PATHS:
        if os.path.exists(p):
            return p
    return None

def fetch_slugs() -> dict:
    chrome_exe = find_chrome()
    print(f"Chrome: {chrome_exe or 'پیدا نشد'}")

    all_captured = []   
    slugs = {}

    with sync_playwright() as p:
        launch_opts = dict(headless=False, args=["--no-sandbox", "--lang=fa-IR"])
        if chrome_exe:
            launch_opts["executable_path"] = chrome_exe

        browser = p.chromium.launch(**launch_opts)
        page = browser.new_page()

        def on_response(resp):
            try:
                if "json" in (resp.headers.get("content-type", "")):
                    body = resp.json()
                    all_captured.append({"url": resp.url, "body": body})
            except Exception:
                pass

        page.on("response", on_response)

        print("بارگذاری bama.ir/car ...")
        page.goto("https://bama.ir/car", wait_until="domcontentloaded", timeout=30000)
        time.sleep(3)

        print("جستجوی دکمه فیلتر استان/شهر ...")
        location_selectors = [
            "text=موقعیت",
            "text=استان",
            "text=شهر",
            "[class*='location']",
            "[class*='province']",
            "[class*='city']",
            "[class*='region']",
            "[class*='filter']",
            "button:has-text('استان')",
            "button:has-text('شهر')",
            "button:has-text('موقعیت')",
            "[data-testid*='location']",
            "[data-testid*='province']",
        ]
        clicked = False
        for sel in location_selectors:
            try:
                page.click(sel, timeout=2000)
                print(f"  کلیک: {sel}")
                time.sleep(2)
                clicked = True
                break
            except Exception:
                continue

        if not clicked:
            print("  دکمه فیلتر پیدا نشد — صبر می‌کنیم...")
            time.sleep(3)

        print(f"تعداد response های JSON دریافتی: {len(all_captured)}")
        for item in all_captured:
            url = item["url"]
            body = item["body"]
            print(f"  بررسی: {url}")
            parsed = _parse_api(body)
            if parsed:
                print(f"  ✅ داده استان/شهر پیدا شد!")
                slugs = parsed
                break

        if not slugs:
            print("اسکن لینک‌های /car/all/ از صفحه ...")
            links = page.query_selector_all("a[href*='/car/all/']")
            print(f"  {len(links)} لینک پیدا شد")
            for link in links:
                href = link.get_attribute("href") or ""
                text = link.inner_text().strip()

                m = re.search(r'/car/all/([a-z][a-z0-9_]+)$', href)
                if m and text:
                    slugs[text] = {"slug": m.group(1), "cities": {}}

        if not slugs:
            print("اسکن لینک‌های استان-شهر ...")
            links = page.query_selector_all("a[href*='/car/all/']")
            for link in links:
                href = link.get_attribute("href") or ""
                text = link.inner_text().strip()
                m = re.search(r'/car/all/([a-z][a-z0-9_]+)-([a-z][a-z0-9_]+)', href)
                if m:
                    prov_slug = m.group(1)
                    city_slug = m.group(2)

                    prov_name = None
                    for name, data in slugs.items():
                        if data["slug"] == prov_slug:
                            prov_name = name
                            break
                    if not prov_name:
                        prov_name = prov_slug
                        slugs[prov_name] = {"slug": prov_slug, "cities": {}}
                    slugs[prov_name]["cities"][text] = city_slug

        debug_file = Path(__file__).parent / "bama_debug_responses.json"
        debug_file.write_text(
            json.dumps([{"url": x["url"]} for x in all_captured], ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        print(f"URLهای capture شده در {debug_file} ذخیره شد")

        browser.close()

    return slugs

def _parse_api(data) -> dict:
    
    slugs = {}
    try:
        items = []
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            for key in ("data", "provinces", "result", "items", "regions", "locations"):
                if key in data and isinstance(data[key], list):
                    items = data[key]
                    break

        if not items:
            return {}

        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or item.get("title") or
                    item.get("fa_name") or item.get("persian_name") or "")
            slug = (item.get("slug") or item.get("en_name") or
                    item.get("english_name") or item.get("code") or "")
            if not name or not slug:
                continue
            if not re.match(r'^[a-z][a-z0-9_-]+$', str(slug)):
                continue

            cities_raw = (item.get("cities") or item.get("children") or
                         item.get("districts") or [])
            cities = {}
            for c in cities_raw:
                if not isinstance(c, dict):
                    continue
                c_name = (c.get("name") or c.get("title") or
                          c.get("fa_name") or c.get("persian_name") or "")
                c_slug = (c.get("slug") or c.get("en_name") or
                          c.get("english_name") or c.get("code") or "")
                if c_name and c_slug:
                    cities[c_name] = c_slug

            slugs[name] = {"slug": slug, "cities": cities}

    except Exception:
        pass

    return slugs if len(slugs) >= 5 else {}  

def inject_into_bama_py(slugs: dict):
    if not BAMA_PY.exists():
        print(f"❌ {BAMA_PY} پیدا نشد")
        return

    content = BAMA_PY.read_text(encoding="utf-8")
    lines = ["    mapping = {\n"]
    for prov_name, prov_data in slugs.items():
        lines.append(f'        # {prov_name}\n')
        lines.append(f'        "{prov_name}": "{prov_data["slug"]}",\n')
        for city_name, city_slug in prov_data["cities"].items():
            lines.append(f'        "{city_name}": "{city_slug}",\n')
    lines.append("    }\n")
    new_mapping = "".join(lines)

    pattern = r'    mapping = \{.+?\n    \}'
    new_content = re.sub(pattern, new_mapping.rstrip(), content, count=1, flags=re.DOTALL)

    if new_content != content:
        BAMA_PY.write_text(new_content, encoding="utf-8")
        print("✅ scrapers/bama.py آپدیت شد")
    else:
        print("⚠️ جایگزینی انجام نشد — bama_slugs.json رو دستی بررسی کنید")

def main():
    print("=" * 50)
    print("  استخراج slug های واقعی از bama.ir")
    print("=" * 50)

    slugs = fetch_slugs()

    if not slugs:
        print("\n❌ استخراج ناموفق")
        print("فایل bama_debug_responses.json رو بفرستید تا بررسی کنیم")
        sys.exit(1)

    OUTPUT_JSON.write_text(
        json.dumps(slugs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total_cities = sum(len(v["cities"]) for v in slugs.values())
    print(f"\n✅ {len(slugs)} استان، {total_cities} شهر → {OUTPUT_JSON}")

    inject_into_bama_py(slugs)

    print("\nخلاصه:")
    for name, data in slugs.items():
        print(f"  {name} ({data['slug']}): {len(data['cities'])} شهر")

if __name__ == "__main__":
    main()
