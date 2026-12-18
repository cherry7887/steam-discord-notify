
import json
import os
import urllib.parse
import urllib.request
import urllib.error

STEAM_ID = "76561199350191255"
API_KEY = os.environ["STEAM_API_KEY"]
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
STATE_FILE = "state.json"


def steam_api(url):
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return json.loads(response.read())
    except Exception as e:
        print("Steam API Error:", e)
        return None


def get_status():
    params = urllib.parse.urlencode({
        "key": API_KEY,
        "steamids": STEAM_ID
    })

    url = (
        "https://api.steampowered.com/ISteamUser/"
        "GetPlayerSummaries/v0002/?" + params
    )

    data = steam_api(url)

    if not data:
        return None

    players = data.get("response", {}).get("players", [])

    if not players:
        return None

    player = players[0]

    return {
        "name": player.get("personaname", "Steam Friend"),
        "game": player.get("gameextrainfo"),
        "game_id": player.get("gameid")
    }


def get_friends_same_game(game_id):
    params = urllib.parse.urlencode({
        "key": API_KEY,
        "steamid": STEAM_ID,
        "relationship": "friend"
    })

    url = (
        "https://api.steampowered.com/ISteamUser/"
        "GetFriendList/v0001/?" + params
    )

    data = steam_api(url)

    if data is None:
        return None

    friends = (
        data.get("friendslist", {})
        .get("friends", [])
    )

    friend_ids = [
        friend.get("steamid")
        for friend in friends
        if friend.get("steamid")
    ]

    matching = []

    for i in range(0, len(friend_ids), 100):
        batch = friend_ids[i:i + 100]

        params = urllib.parse.urlencode({
            "key": API_KEY,
            "steamids": ",".join(batch)
        })

        url = (
            "https://api.steampowered.com/ISteamUser/"
            "GetPlayerSummaries/v0002/?" + params
        )

        result = steam_api(url)

        if result is None:
            return None

        players = result.get("response", {}).get("players", [])

        for player in players:
            if str(player.get("gameid", "")) == str(game_id):
                matching.append({
                    "id": player.get("steamid"),
                    "name": player.get("personaname", "フレンド")
                })

    return matching


def send_discord(message):
    data = json.dumps({
        "content": message
    }).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "SteamDiscordNotify/1.0"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()

        print("Discord notification sent.")
        return True

    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")

        print("Discord HTTP Error:", e.code)
        print("Discord response:", error_body)

        raise

    except Exception as e:
        print("Discord connection error:", repr(e))
        raise


def main():
    current = get_status()

    if current is None:
        print("Steam status unavailable. State unchanged.")
        return

    current_game = current.get("game")
    current_game_id = current.get("game_id")
    current_name = current.get("name", "Steam Friend")

    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                previous = json.load(f)
        except Exception:
            previous = {
                "game": None,
                "friends_same_game": []
            }
    else:
        previous = {
            "game": None,
            "friends_same_game": []
        }

    previous_game = previous.get("game")
    previous_friends = previous.get("friends_same_game", [])

    print("Previous game:", previous_game)
    print("Current game:", current_game)

    # 初回は現在の状態を保存するだけ
    if not os.path.exists(STATE_FILE):
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "game": current_game,
                "friends_same_game": []
            }, f, ensure_ascii=False)

        print("Initial state saved.")
        return

    # ゲーム開始
    if current_game and not previous_game:
        send_discord(
            f"🎮 **{current_name}さんがゲームを開始しました！**\n"
            f"🎮 {current_game}"
        )

    # ゲーム終了
    elif previous_game and not current_game:
        send_discord(
            f"🛑 **{current_name}さんがゲームを終了しました！**\n"
            f"🎮 {previous_game}"
        )

    # 別ゲームに切り替え
    elif current_game and previous_game and current_game != previous_game:
        send_discord(
            f"🔄 **{current_name}さんがゲームを切り替えました！**\n"
            f"終了：{previous_game}\n"
            f"開始：{current_game}"
        )

    # 同じゲームをしているフレンドを確認
    if current_game and current_game_id:
        friends = get_friends_same_game(current_game_id)

        if friends is not None:
            previous_ids = {
                friend.get("id")
                for friend in previous_friends
            }

            new_friends = [
                friend for friend in friends
                if friend.get("id") not in previous_ids
            ]

            if new_friends:
                names = "\n".join(
                    f"・{friend['name']}"
                    for friend in new_friends
                )

                send_discord(
                    f"👥 **同じゲームをプレイ中のフレンドがいます！**\n"
                    f"🎮 {current_game}\n"
                    f"{names}\n"
                    f"※同じパーティーで遊んでいるとは限りません。"
                )

            current_friends = friends

        else:
            print("Friend list unavailable. Keeping previous friend state.")
            current_friends = previous_friends

    else:
        current_friends = []

    # 状態を保存
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "game": current_game,
            "friends_same_game": current_friends
        }, f, ensure_ascii=False)

    print("State saved.")


if __name__ == "__main__":
    main()

