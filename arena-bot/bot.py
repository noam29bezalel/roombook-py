"""Arena bot. Three decisions: the room, the hour and the price."""

import random
from datetime import date, timedelta

LAST_DAY_SHARE = 0.6                                  # on the last day there is less reason to save credits
BASE = 0.15                                           # share of a need's value that we bid on a quiet place
seen = []                                             # winning bids of the other players, from earlier days
paid = []                                             # what the others paid, from earlier days
known = {}                                            # booking id -> what we saw about it when it was won


def play(game, phase):
    """The arena calls this twice a day: first with phase "bids", then with phase "trading"."""
    if phase == "bids":
        bid_for_today(game)
    else:
        trade_for_today(game)


def bid_for_today(game):
    market = game.see_market()
    status = game.my_status()
    today = market["round"] - 1                       # needs count the days from 0 (Sunday)
    rules = game.rules()
    remember(market, status["agent"])
    status["_lost"] = count_lost(market, status, today)
    status["_last_day"] = market["round"] == market["rounds"]
    needs = [need for need in status["needs"] if need["day"] == today]
    for need in sorted(needs, key=lambda need: need["value"], reverse=True):  # best need first
        room, start = choose_place(need, market["rooms"])
        credits = choose_credits(need, status, rules, room, start)
        if room is None or credits < 1:
            continue
        end = add_minutes(start, need["minutes"])
        if game.place_bid(room["room_id"], start, end, credits)["ok"]:
            status["open_bids_credits"] += credits    # this money is taken until the bids are cleared
            room["free_30min_starts"] = [s for s in room["free_30min_starts"] if not start <= s < end]


def count_lost(market, status, today):
    """Needs of earlier days that no booking of ours covers."""
    missing, _ = match_needs(status, market, today, {"length_rule": "at_least"})
    return sum(need["day"] < today for need in missing)


def match_needs(status, market, today, rules):
    """Give each need one booking that covers it, best need first. Return (needs without one, unused bookings)."""
    rooms = {room["room_id"]: room for room in market["rooms"]}
    now = date.fromisoformat(market["date"])
    unused = list(status["bookings"])
    missing = []
    for need in sorted(status["needs"], key=lambda need: need["value"], reverse=True):
        day = (now + timedelta(days=need["day"] - today)).isoformat()
        match = next((b for b in unused if covers(need, b, rooms, day, rules)), None)
        if match:
            unused.remove(match)
        else:
            missing.append(need)
    return missing, unused


def covers(need, booking, rooms, day, rules):
    """Does this booking cover this need on this date?"""
    minutes = to_minutes(booking["end"][-5:]) - to_minutes(booking["start"][-5:])
    long_enough = minutes == need["minutes"] if rules["length_rule"] == "exact" else minutes >= need["minutes"]
    return booking["start"][:10] == day and long_enough and fits(need, rooms[booking["room_id"]])


def trade_for_today(game):
    """TS2: buy a booking that covers a missing need. TS1: offer bookings we cannot use for sale."""
    market = game.see_market()
    rules = game.rules()
    remember_winners(market)
    today = market["round"] - 1
    rooms = {room["room_id"]: room for room in market["rooms"]}
    now = date.fromisoformat(market["date"])

    for offer in game.my_status()["open_offers_to_you"]:
        status = game.my_status()
        missing, _ = match_needs(status, market, today, rules)
        if offer["get"] or len(offer["give"]) != 1 or offer["give"][0] not in known:
            continue                                  # never give up a booking; never buy what we cannot see
        booking = known[offer["give"][0]]
        day = booking["start"][:10]
        if sum(b["start"][:10] == day for b in status["bookings"]) >= 2:
            continue                                  # at most 2 bookings a day
        for need in missing:
            need_day = (now + timedelta(days=need["day"] - today)).isoformat()
            if need["day"] < today or not covers(need, booking, rooms, need_day, rules):
                continue
            reserve = sum(int(n["value"] * 0.3) + 1 for n in missing if n["day"] > need["day"])
            can_pay = status["balance"] - status["open_bids_credits"] - reserve
            if -offer["credits"] <= min(need["value"] // 2, can_pay):   # below 0 means we pay
                game.accept_trade(offer["id"])
                break

    if rules["trades"] != "booking_or_credits":
        return
    status = game.my_status()
    _, unused = match_needs(status, market, today, rules)
    others = {bid["agent"] for bid in known.values() if bid["agent"] != status["agent"]}
    for booking in unused:
        if booking["start"][:10] >= market["date"]:
            for agent in sorted(others):
                game.offer_trade(agent, [booking["id"]], [], -max(booking["price"] + 1, 6))


def remember_winners(market):
    """Today's winners are published after the bids are cleared."""
    for bid in market["last_winning_bids"]:
        known[bid["booking_id"]] = bid


def remember(market, me):
    """Keep where the others won. A new match starts with an empty memory."""
    if market["round"] == 1:
        seen.clear()
        paid.clear()
        known.clear()
    for bid in market["last_winning_bids"]:
        known[bid["booking_id"]] = bid
        if bid["agent"] != me:
            seen.append((bid["room_id"], bid["start"][-5:], bid["end"][-5:]))
            paid.append(bid["credits"])


def crowd(room, start, minutes):
    """How many times did others win this room at these hours?"""
    end = add_minutes(start, minutes)
    return sum(room["room_id"] == r and start < e and s < end for r, s, e in seen)


def choose_place(need, rooms):
    """Return a room and a start time, or (None, None) to skip this need."""
    # Rule: of all the places that fit, take one where others won the least. Random between equals.
    places = [(room, start) for room in rooms if fits(need, room) for start in free_starts(need, room)]
    if not places:
        return None, None
    return min(places, key=lambda place: (crowd(*place, need["minutes"]) + popular(*place, need, rooms),
                                          random.random()))


def popular(room, start, need, rooms):
    """A guess before we have seen anything: simple bots take the smallest room that fits, at round hours."""
    smaller = [r for r in rooms if fits(need, r) and r["capacity"] < room["capacity"]]
    score = 0.0 if smaller else 1.0                   # the smallest fitting room is where simple bots go
    if start[-2:] == "00" and "09" <= start[:2] <= "12":
        score += 1.0
    return score


def choose_credits(need, status, rules, room=None, start=None):
    """Return how many credits to bid: a whole number. 0 means no bid."""
    # Rule: bid a small share of the value, more where others won before, and more after we lost a need.
    can_pay = status["balance"] - status["open_bids_credits"]
    value = need["value"]
    if rules["leftover_credit_value"] <= 0:
        return min(value, can_pay)
    share = BASE + 0.1 * lost_needs(status)
    if room is not None and crowd(room, start, need["minutes"]) > 0:
        share += 0.15
    price = int(value * min(share, 0.6)) + 1
    if status["_last_day"]:                           # nothing to save for any more
        price = max(price, int(value * LAST_DAY_SHARE))
    return min(price, can_pay)


def lost_needs(status):
    """How many needs of earlier days did we not get? (counted in bid_for_today)"""
    return status["_lost"]


def free_starts(need, room):
    """Every start time where the whole booking fits in this room."""
    return [start for start in room["free_30min_starts"] if is_free(room, start, need["minutes"])]


def fits(need, room):
    """Is the room good enough for this need?"""
    return room["capacity"] >= need["group_size"] and (room["has_screen"] or not need["screen"])


def is_free(room, start, minutes):
    """Is the room free from `start`, for `minutes`?"""
    for passed in range(0, minutes, 30):
        if add_minutes(start, passed) not in room["free_30min_starts"]:
            return False
    return True


def to_minutes(clock):
    hour, minute = map(int, clock.split(":"))
    return hour * 60 + minute


def add_minutes(start, minutes):
    """add_minutes("10:30", 90) is "12:00"."""
    hour, minute = map(int, start.split(":"))
    total = hour * 60 + minute + minutes
    return f"{total // 60:02d}:{total % 60:02d}"
