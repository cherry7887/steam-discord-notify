import json
import os
import urllib.parse
import urllib.request
import urllib.error

STEAM_ID = "76561199350191255"
API_KEY = os.environ["STEAM_API_KEY"]
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]


def get_status():
    params = urllib.parse.urlencode({
        "key": API_KEY,
        "steamids": STEAM_ID
    })

    url = (
        "https://api.steampowered.com/ISteamUser/"
        "GetPlayerSummaries/v0002/?" + params
    )

    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            data = json.loads(response.read())
    except Exception as e:
        print("Steam API Error:", e)
        return None

    players = data.get("response", {}).get("players", [])

    if not players:
        print("Steam player information could not be retrieved.")
        return None

    player = players[0]

    return {
        "name": player.get("personaname", "Steam Friend"),
        "game": player.get("gameextrainfo"),
        "game_id": player.get("gameid")
    }


def send_discord(message):
    data = json.dumps({
        "content": message
    }).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "SteamMonitor/1.0"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()

        print("Discord notification sent.")

    except urllib.error.HTTPError as e:
        print("Discord Error:", e.code)

        try:
            error_body = e.read().decode("utf-8")
            print("Discord response:", error_body)
        except Exception:
            pass

        raise


def main():
    current = get_status()

    # Steam APIから正常に取得できなかった場合は
    # 「ゲーム終了」と判定しない
    if current is None:
        print("Steam status could not be checked. State will not be changed.")
        return

    current_game = current.get("game")
    current_name = current.get("name", "Steam Friend")

    state_file = "state.json"

    # 前回の状態を読み込む
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                previous = json.load(f)
        except Exception:
            previous = {"game": None}
    else:
        previous = {"game": None}

    previous_game = previous.get("game")

    print("Previous:", previous_game)
    print("Current:", current_game)

    # 初回実行
    # いきなり「ゲーム開始」と通知しない
    if not os.path.exists(state_file):
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(
                {"game": current_game},
                f,
                ensure_ascii=False
            )

        print("Initial state saved.")
        return

    # ゲームを開始した
    if current_game and not previous_game:
        send_discord(
            f"🎮 **{current_name}さんがゲームを開始しました！**\n"
            f"🎮 {current_game}"
        )

    # ゲームを終了した
    elif previous_game and not current_game:
        send_discord(
            f"🛑 **{current_name}さんがゲームを終了しました！**\n"
            f"🎮 {previous_game}"
        )

    # 別のゲームに切り替えた
    elif current_game and previous_game and current_game != previous_game:
        send_discord(
            f"🛑 **{current_name}さんがゲームを終了しました！**\n"
            f"🎮 {previous_game}"
        )

        send_discord(
            f"🎮 **{current_name}さんがゲームを開始しました！**\n"
            f"🎮 {current_game}"
        )

    # 現在の状態を保存
    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(
            {"game": current_game},
            f,
            ensure_ascii=False
        )


if __name__ == "__main__":
    main()
