"""My arena bot. Three decisions are open: TODO 1, 2 and 3.

The code around them runs, but it has bugs, like any first draft. Nothing here tells you where they are.
"""


def play(game, phase):
    """The arena calls this twice a day: first with phase "bids", then with phase "trading"."""
    if phase == "bids":
        bid_for_today(game)


def bid_for_today(game):
    market = game.see_market()
    status = game.my_status()
    today = market["round"] - 1                       # needs count the days from 0 (Sunday)
    for need in status["needs"]:
        if need["day"] != today:
            continue
        room = choose_room(need, market["rooms"])
        if room is None:
            continue
        start = choose_start(need, room)
        status = game.my_status()                     # read again: an earlier bid today changed open_bids_credits
        credits = choose_credits(need, status)
        if start is None or credits < 1:
            continue
        game.place_bid(room["room_id"], start, add_minutes(start, need["minutes"]), credits)


def choose_room(need, rooms):
    """Return one of `rooms`, or None to skip this need.

    need: {"minutes": 90, "group_size": 5, "screen": True, "value": 30, ...}
    room: {"room_id": "R103", "capacity": 6, "has_screen": True, "free_30min_starts": ["08:00", "08:30", ...]}
    """
    # TODO 1. Must: the room covers the need (rules/core-rules.md, "Score").
    # You decide: which room, when several fit?  (fits() below may help)
    # My rule: the smallest room that fits AND has a long enough free start; first one on a tie.
    best = None
    for room in rooms:
        if not fits(need, room):
            continue
        if choose_start(need, room) is None:      # no free start long enough in this room
            continue
        if best is None or room["capacity"] < best["capacity"]:
            best = room
    return best


def choose_start(need, room):
    """Return a start time such as "10:00", or None."""
    # TODO 2. Must: the room is free from the start to the end of the booking.
    # You decide: which hour? Where will the other players be?  (is_free() below may help)
    # My rule: the earliest hour where the room is free for the whole booking.
    for start in sorted(room["free_30min_starts"]):
        if is_free(room, start, need["minutes"]):
            return start
    return None


def choose_credits(need, status):
    """Return how many credits to bid: a whole number. 0 means no bid."""
    # TODO 3. Must: never more than you can pay.
    # You decide: what is this need worth to you? A credit you keep is worth points too.
    # My rule: bid 0.2 of the value if it is worth 10 or less, 0.6 if it is worth 40 or more,
    # otherwise half (at least 1), but never more than balance minus my open bids.
    # The 10 and the 40 come from these three bots' data.
    if need["value"] <= 10:
        want = max(1, round(need["value"] * 2 / 10))
    elif need["value"] >= 40:
        want = max(1, round(need["value"] * 6 / 10))
    else:
        want = max(1, round(need["value"] / 2))
    can_pay = status["balance"] - status["open_bids_credits"]
    credits = min(want, can_pay)
    if credits < 1:
        return 0
    return int(credits)


def fits(need, room):
    """Is the room good enough for this need?"""
    return room["capacity"] >= need["group_size"] and (room["has_screen"] or not need["screen"])


def is_free(room, start, minutes):
    """Is the room free from `start`, for `minutes`?"""
    for passed in range(0, minutes, 30):              # every slot the booking covers, the last one too
        if add_minutes(start, passed) not in room["free_30min_starts"]:
            return False
    return True


def add_minutes(start, minutes):
    """add_minutes("10:30", 90) is "12:00"."""
    hour, minute = map(int, start.split(":"))
    total = hour * 60 + minute + minutes
    return f"{total // 60:02d}:{total % 60:02d}"
