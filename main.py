from playwright.sync_api import sync_playwright
import pandas as pd
from datetime import datetime
from pathlib import Path
import re

desktop = Path.home() / "Desktop"
EXCEL_FILE = desktop / "linkedin_public_tracker.xlsx"


def clean_url(url):
    return url.split("?")[0]


def extract_number(text):
    text = text.lower()
    text = text.replace(",", "")
    text = text.replace(" ", "")

    match = re.search(r"(\d+(\.\d+)?)(k|m)?", text)

    if not match:
        return 0

    number = float(match.group(1))
    suffix = match.group(3)

    if suffix == "k":
        number *= 1000
    elif suffix == "m":
        number *= 1000000

    return int(number)


def find_number_before_word(text, words):
    patterns = []

    for word in words:
        patterns.append(rf"(\d+(?:[.,]\d+)?[kKmM]?)\s+{word}")
        patterns.append(rf"(\d+(?:[.,]\d+)?[kKmM]?)\s*{word}")

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return extract_number(match.group(1))

    return 0


def scrape_linkedin_post(post_url):
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        context = browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            )
        )

        page = context.new_page()

        page.goto(
            post_url,
            wait_until="domcontentloaded",
            timeout=30000
        )

        page.wait_for_timeout(7000)

        text = page.locator("body").inner_text()

        browser.close()

    lower_text = text.lower()

    likes = find_number_before_word(
        lower_text,
        ["reaction", "reactions", "like", "likes"]
    )

    comments = find_number_before_word(
        lower_text,
        ["comment", "comments"]
    )

    reposts = find_number_before_word(
        lower_text,
        ["repost", "reposts", "share", "shares"]
    )

    return likes, comments, reposts


post_url = input("Paste LinkedIn post URL: ").strip()
post_url = clean_url(post_url)

likes, comments, reposts = scrape_linkedin_post(post_url)

new_row = pd.DataFrame([{
    "Post URL": post_url,
    "Likes": likes,
    "Comments": comments,
    "Reposts": reposts,
    "Checked At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}])

if EXCEL_FILE.exists():
    old_df = pd.read_excel(EXCEL_FILE)
    final_df = pd.concat([old_df, new_row], ignore_index=True)
else:
    final_df = new_row

try:
    final_df.to_excel(EXCEL_FILE, index=False)
    print(f"Saved to Desktop: {EXCEL_FILE}")

except PermissionError:
    backup_file = desktop / f"linkedin_public_tracker_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    final_df.to_excel(backup_file, index=False)
    print(f"Excel file was open. Saved backup to Desktop: {backup_file}")

print("Done.")