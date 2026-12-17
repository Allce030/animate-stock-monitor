import os
import sys
import requests
from playwright.sync_api import sync_playwright

TARGET_URL = "https://www.animate-onlineshop.jp/products/detail.php?product_id=3580738"
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

def send_discord_notification(message):
    if not WEBHOOK_URL:
        print("エラー: DISCORD_WEBHOOK_URL が設定されていません。")
        sys.exit(1)
        
    payload = {"content": message}
    response = requests.post(WEBHOOK_URL, json=payload)
    if response.status_code == 204:
        print("Discordへの通知に成功しました。")
    else:
        print(f"Discordへの通知に失敗しました: {response.status_code}")

def check_stock():
    with sync_playwright() as p:
        # 実際のChromeブラウザをヘッドレス（画面なし）モードで起動
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="ja-JP"
        )
        page = context.new_page()

        try:
            # ページにアクセスし、ネットワークが落ち着くまで待機
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)
            # カートボタン周辺の要素が表示されるまで最大15秒待機
            page.wait_for_selector("div.cart_buttons_wrap", timeout=15000)
        except Exception as e:
            print(f"ページの読み込み、または要素の取得に失敗しました: {e}")
            browser.close()
            return

        # テキストを取得
        area_text = page.locator("div.cart_buttons_wrap").inner_text().strip()
        # 改行や余分な空白を整理して表示
        clean_text = " ".join(area_text.split())
        print(f"現在の取得テキスト: {clean_text}")

        # 判定条件
        is_in_stock = (
            "カートに入れる" in clean_text or 
            ("在庫なし" not in clean_text and "販売終了" not in clean_text)
        )

        if is_in_stock:
            title_locator = page.locator("h1")
            product_name = title_locator.first.inner_text().strip() if title_locator.count() > 0 else "対象商品"
            
            msg = (
                f"🚨 **【在庫復活・販売開始の可能性あり！】**\n"
                f"**商品名:** {product_name}\n"
                f"**URL:** {TARGET_URL}"
            )
            send_discord_notification(msg)
        else:
            print("現在在庫なし（または販売終了）です。通知はスキップします。")

        browser.close()

if __name__ == "__main__":
    check_stock()
