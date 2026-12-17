import os
import sys
import requests
from bs4 import BeautifulSoup

# 監視対象URLとDiscord Webhook URLの取得
TARGET_URL = "https://www.animate-onlineshop.jp/products/detail.php?product_id=3580738"
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

def send_discord_notification(message):
    if not WEBHOOK_URL:
        print("エラー: DISCORD_WEBHOOK_URL が設定されていません。")
        sys.exit(1)
        
    payload = {
        "content": message
    }
    response = requests.post(WEBHOOK_URL, json=payload)
    if response.status_code == 204:
        print("Discordへの通知に成功しました。")
    else:
        print(f"Discordへの通知に失敗しました: {response.status_code}")

def check_stock():
    # アクセスブロックを回避するためのUser-Agent設定
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(TARGET_URL, headers=headers, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"ページの取得に失敗しました: {e}")
        return

    soup = BeautifulSoup(response.text, "html.parser")
    
    # カートボタン周辺の要素を取得
    cart_area = soup.find("div", class_="cart_buttons_wrap")
    
    if not cart_area:
        print("対象要素(.cart_buttons_wrap)が見つかりませんでした。HTML構造が変わったか、アクセス制限の可能性があります。")
        return

    area_text = cart_area.get_text(strip=True)
    print(f"現在の取得テキスト: {area_text}")

    # 判定条件: 「カートに入れる」が含まれる、または「在庫なし」「販売終了」のどちらも消えた場合
    is_in_stock = (
        "カートに入れる" in area_text or 
        ("在庫なし" not in area_text and "販売終了" not in area_text)
    )

    if not is_in_stock:
        # 商品タイトルも取得して通知に含める
        title_tag = soup.find("h1")
        product_name = title_tag.get_text(strip=True) if title_tag else "対象商品"
        
        msg = (
            f"🚨 **【在庫復活・販売開始の可能性あり！】**\n"
            f"**商品名:** {product_name}\n"
            f"**URL:** {TARGET_URL}"
        )
        send_discord_notification(msg)
    else:
        print("現在在庫なし（または販売終了）です。通知はスキップします。")

if __name__ == "__main__":
    check_stock()
