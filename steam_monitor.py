import json
import os
import urllib.parse
import urllib.request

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

    with urllib.request.urlopen(url, timeout=20) as response:
        data = json.loads(response.read())

    players = data.get("response", {}).get("players", [])

    if not players:
        return None

    player = players[0]

    return {
        "name": player.get("personaname", "Steam Friend"),
        "game": player.get("gameextrainfo"),
        "game_id": player.get("gameid")
    }


def send_discord(name, game):
    message = {
        "content": f"🎮 **{name}さんがゲームを開始しました！**\n🎮 {game}"
    }

    data = json.dumps(message).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        response.read()


def main():
    current = get_status()

    if current is None:
        print("Steam player information could not be retrieved.")
        return

    current_game = current.get("game")

    state_file = "state.json"

    if os.path.exists(state_file):
        with open(state_file, "r", encoding="utf-8") as f:
            previous = json.load(f)
    else:
        previous = {"game": None}

    previous_game = previous.get("game")

    print("Previous:", previous_game)
    print("Current:", current_game)

    # ゲームを新しく開始した場合だけ通知
    if current_game and current_game != previous_game:
        send_discord(current["name"], current_game)
        print("Discord notification sent.")

    # 現在の状態を保存
    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(
            {"game": current_game},
            f,
            ensure_ascii=False
        )


if __name__ == "__main__":
    main()
