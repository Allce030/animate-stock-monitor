import os
import sys
import requests
from playwright.sync_api import sync_playwright

# GitHub Secretsから環境変数を取得
TARGET_URL = os.environ.get("TARGET_URL")
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")


def send_discord_notification(message: str):
    if not DISCORD_WEBHOOK_URL:
        print("エラー: DISCORD_WEBHOOK_URL が設定されていません。", file=sys.stderr)
        sys.exit(1)

    payload = {
        "content": message,
        "username": "在庫監視Bot",
    }
    response = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=10)
    response.raise_for_status()
    print("Discordへ通知を送信しました。")


def check_stock():
    if not TARGET_URL:
        print("エラー: TARGET_URL が設定されていません。", file=sys.stderr)
        sys.exit(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="ja-JP",
        )
        page = context.new_page()

        try:
            # ログにURLが出力されないよう伏せて表示
            print("対象ページへアクセス中...")
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)

            # ページタイトルから商品名を取得
            page_title = page.title()

            # カートボタン領域が表示されるまで待機
            cart_wrap = page.locator("div.cart_buttons_wrap")
            cart_wrap.wait_for(state="attached", timeout=15000)

            # 領域内のテキストを取得
            wrap_text = cart_wrap.inner_text()
            print(f"取得テキスト: {wrap_text.strip()!r}")

            # 判定条件：「カートに入れる」が存在し、かつ「在庫なし」が含まれていない場合
            if "カートに入れる" in wrap_text and "在庫なし" not in wrap_text:
                print("【在庫あり】判定！通知を送信します。")
                msg = (
                    "🎉 **在庫が復活しました！**\n"
                    f"{page_title}\n"
                    f"{TARGET_URL}"
                )
                send_discord_notification(msg)
            else:
                print("現在は在庫なし（または購入不可状態）です。")

        except Exception as e:
            print(f"監視処理中にエラーが発生しました: {e}", file=sys.stderr)
            sys.exit(1)
        finally:
            browser.close()


if __name__ == "__main__":
    check_stock()
