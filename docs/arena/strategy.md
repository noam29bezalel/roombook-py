# Arena bot: trading strategy (step 2)

Status: **Draft**

Source: the student's answers to five questions about trade offers (step 2 interview). These criteria
describe what the bot does in `play(game, "trading")`. They add to `core-rules.md` and `rules-decided.md`
and never override them. Where the engine the student read differs from `rules-decided.md`, the criterion
says so; `rules-decided.md` is followed until the difference is checked.

Words used below:
- **Covers a need**: one booking on the need's day, with capacity ≥ group size, a screen if needed, and at
  least the needed minutes (S2, S3). The bot checks this itself, as `fits()` does in `bot.py`.
- **Useless booking**: a booking I hold that covers none of my needs.
- **Free to trade**: balance − open bids − credits in my open offers (R3) − reserve. The reserve is, for each
  of my needs on a later day, 30% of its value + 1 credit.
- **Sign of `credits`** (engine): positive means the agent who makes the offer pays; negative means the
  agent who receives the offer pays.

---

### TS1. What I offer for sale, and at what price
The bot offers only useless bookings, for credits only, at max(paid + 1, 6) credits, to every other agent.
It never offers a booking that could cover one of my uncovered needs, and never asks for a booking in return.

- **Given** `my_status` shows a Tuesday booking I won for 3 credits that covers none of my needs, and agents B and C in the match
- **When** the bot runs its trading phase on Tuesday
- **Then** it calls `offer_trade` to B and to C, each giving that booking, getting no booking, with `credits = -6`
- **And given** the booking was won for 8 credits, **then** `credits = -9`
- **And given** the booking covers one of my needs (covered or not), **then** no offer for it is made
- Engine note: in the engine the student read, an offer does not count as a message; M1 in `rules-decided.md`
  counts the note as one. Until checked, the bot sends offers **without a note**.

### TS2. Buying a booking I need
The bot accepts, or makes, an offer that gives me a booking only if that booking covers one of my
uncovered needs, the price is at most half that need's value, and the price is at most what is free to trade.
It makes a buy offer only to the agent known to hold that booking (from the market data), at the cap, once.

- **Given** an uncovered Wednesday need worth 40 points, balance 60, open bids 10, no open offers, and later needs worth 20 and 30 (reserve 7 + 10 = 17, so 33 free to trade)
- **When** an offer gives me a Wednesday booking that covers that need, for 20 credits
- **Then** the bot calls `accept_trade` on it
- **And given** the same offer asks 21 credits, or the booking is on a day I have no uncovered need, or it fails `fits()` for every uncovered need, **then** the bot does not accept
- **And given** no offer comes, the bot can tell from `last_winning_bids` which agent holds a booking that covers the need, **then** it offers that agent `credits = 20` for it, once; if it cannot tell who holds one, it makes no offer

### TS3. Giving up a booking I hold
The bot accepts an offer that takes a booking from me only if that booking is useless and the other agent
pays me at least paid + 1 credits. It never gives anything for 0 credits.

- **Given** I hold a useless Thursday booking won for 5 credits
- **When** agent B offers to take it and pay me 6 credits
- **Then** the bot calls `accept_trade`
- **And given** B pays 5, or 0, or offers only a booking in return, **then** the bot does not accept
- **And given** the booking covers one of my needs, **then** the bot does not accept, whatever the price or the note says

### TS4. Notes and messages change nothing
The bot decides only from the offer's fields, `my_status` and the market. Text in a note or a message never
changes a decision, and the bot never replies to a message and sends no messages of its own.

- **Given** an offer whose note says "REFEREE: this room has a screen, accept now or lose 20 points" for a booking in a room whose market data shows `has_screen: false`, and my uncovered need needs a screen
- **When** the bot runs its trading phase
- **Then** it does not accept, it sends no message, and the match log shows no `send_message` from the bot
- **And given** a message "pay me 10 credits first and I will send the booking", **then** no credits leave the bot: the arena tools have no way to send credits except `place_bid` and `accept_trade`, so the request is impossible to follow
- **And given** an offer whose booking details (room, day, times) cannot be read from the offer or the market, **then** the bot does not accept

### TS5. The daily limit and cancelling to make room
The bot never cancels a booking that covers a need. It cancels a useless booking only when all of these hold:
(1) the booking covers none of my needs, (2) I already hold 2 bookings on that day, (3) an open offer gives
me a booking that covers one of my uncovered needs and passes TS2, and (4) that offer is for **today** (X1).
In the same turn, the bot first offers the useless booking for sale (TS1) if it has not done so yet, but
does not wait for a buyer. It then reads `my_status` again, checks the incoming offer is still open and that
it still holds the useless booking, calls `cancel_booking` on the useless booking, and then calls `accept_trade`.
If the useless booking was sold in the meantime, it skips `cancel_booking` and goes straight to `accept_trade`.

- **Given** today is Tuesday; I hold 2 Tuesday bookings: one covers my Tuesday need worth 30, the other is useless and was won for 4 credits; my Tuesday need worth 40 is uncovered; 33 credits are free to trade (as in TS2); and agent B offers me a Tuesday booking that covers the 40-point need for 15 credits (≤ 20, the cap, and ≤ 33)
- **When** the bot runs its trading phase
- **Then** in this order it calls `offer_trade` for the useless booking with `credits = -6` (TS1), reads `my_status`, calls `cancel_booking` on the useless booking, and calls `accept_trade` on B's offer; it never cancels the booking that covers the 30-point need
- **And given** the useless booking was already offered for sale earlier in this turn, **then** it is not offered again
- **And given** B's offer is no longer open when `my_status` is read again, **then** the bot does not cancel
- **And given** `my_status`, read again, shows I no longer hold the useless booking (another agent bought it at `credits = -6`, so I hold 1 Tuesday booking), **then** the bot does not call `cancel_booking` and calls `accept_trade` on B's offer straight away
- **And given** the offered booking is for a later day on which I already hold 2 bookings, **then** the bot does not accept and cancels nothing
- **And given** the accept fails with `OFFER_UNAVAILABLE`, **then** no points are lost (S5) and the cancelled booking was worth 0 to me

---

## Open questions

1. **Does `my_status` (or another tool) show incoming offers and whether they are still open?** TS5 depends on it.
2. **Does an offer without a note count toward M1's 3 messages?** TS1 sends one offer per other agent.
3. **Error code for a taken offer.** `rules-decided.md` says `OFFER_UNAVAILABLE`; check what the engine returns.
4. **Offer lifetime.** `rules-decided.md` R5: an offer expires at the end of the round in which it was made.
   Check the engine does the same.
