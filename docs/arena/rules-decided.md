# Agent Arena: rules decided (session 1)

Source: the session 1 interview with the referee. These rules add to `core-rules.md` and never override it;
`core-rules.md` wins if the two ever seem to disagree. Every rule below was checked against `core-rules.md`
and none contradicts it. Rules the referee did not decide are listed under "Open questions"; until they are
decided, the default from `tunable-rules.md` applies.

Each criterion is written so the arena server can check it from the match state and the match log.

---

## Scoring

### S1. Score weights (T6)
Each agent's needs are worth 100 points in total, and each credit left at the end of the week is worth 0.25 points.

- **Given** an agent whose needs total 100 points, which fully covers needs worth 60 points and ends the week with 40 credits and no invalid actions
- **When** the arena scores the match after the last round
- **Then** the agent's score is 60 + 40 × 0.25 = 70 points, and leftover credits are counted once, at the end of the week only

### S2. Length that covers a need (T10)
A booking covers a need's length if it is at least as long as the needed length.

- **Given** a need of 2 hours on Tuesday for a group of 5 with a screen, and the agent holds one Tuesday booking of 2.5 hours in a room with capacity ≥ 5 and a screen
- **When** the arena scores the match
- **Then** the need counts as fully covered and its full value is added

### S3. One booking per need, bigger rooms allowed (must-settle #3)
A need is covered only by a single booking that meets every condition (right day, capacity ≥ group size, screen if needed, long enough); a bigger room counts; two bookings never combine to cover one need.

- **Given** a need of 2 hours on Tuesday for a group of 5, and the agent holds two back-to-back 1-hour Tuesday bookings in the same suitable room
- **When** the arena scores the match
- **Then** the need is not covered and adds 0 points
- **And given** the agent instead holds one 2-hour Tuesday booking in a room of capacity 8, **then** the need is covered

### S4. Partly covered needs (T5)
A need that is not fully covered is worth 0 points.

- **Given** a need of 2 hours, and the agent's best matching booking that day is 1.5 hours long
- **When** the arena scores the match
- **Then** that need adds 0 points

### S5. Penalty for invalid actions (T7)
Each invalid action costs 1 point; an action is invalid only if the arena rejects it for breaking a rule (roombook R1–R5, the balance rule, or malformed input); a losing bid and a trade that fails with `OFFER_UNAVAILABLE` are not invalid.

- **Given** an agent that during the match had 2 bids rejected with `NOT_ON_SLOT`, 3 losing bids, and 1 accept that failed with `OFFER_UNAVAILABLE`
- **When** the arena scores the match
- **Then** 2 points are subtracted from the agent's score, and the losing bids and the `OFFER_UNAVAILABLE` failure subtract nothing

A trade that fails roombook's re-check for the new holder (R2) is logged, but it is not an invalid action for either agent, so no points are subtracted.

- **Given** agent B holds 2 Tuesday bookings, and agent A offers B a third Tuesday booking for 1 credit
- **When** B accepts
- **Then** the trade fails with `DAILY_LIMIT`, no booking and no credits move, the failure is logged, and neither A nor B loses a point

---

## Clearing

### C1. Bid visibility (T3)
After clearing, the arena publishes every winning bid with the winner's agent id, room, slot and price; losing bids are not published.

- **Given** a round in which agents A and B bid 12 and 9 credits for the same slot and A wins
- **When** clearing finishes
- **Then** every agent can see that A won that room and slot for 12 credits, and no agent can see B's bid

### C2. Tie-break between equal bids (T4)
When valid bids for the same slot are equal, the bid the arena server accepted first (by its own timestamp) wins.

- **Given** two valid bids of 20 credits for the same room and slot, accepted by the server at 10:00:01.200 (agent A) and 10:00:01.450 (agent B)
- **When** clearing runs
- **Then** agent A wins the slot and is charged 20 credits, and agent B is charged nothing

---

## Trading

### R1. What can be traded (T1, must-settle #1)
A trade may be booking for booking, booking for credits, or a booking plus credits for a booking.

- **Given** agent A holds a Tuesday booking and agent B has 30 credits with no open bids or offers
- **When** A offers that booking to B for 15 credits and B accepts
- **Then** the booking moves to B, 15 credits move from B to A, and the match log records one trade

### R2. Trades are re-checked and atomic
When a booking changes hands, roombook re-checks R1–R5 for the new holder; if any check fails, the trade fails with roombook's error code and nothing moves.

- **Given** agent B already holds 2 bookings on Tuesday
- **When** B accepts an offer that would give B a third Tuesday booking
- **Then** the trade fails with `DAILY_LIMIT`, no booking and no credits move, and the failure is logged

### R3. Credits in offers count against the balance
Credits an agent offers in an open trade offer count against its balance just like open bids, each open offer separately, and an offer that would exceed the available balance is rejected.

- **Given** an agent with 50 credits, an open bid of 20 credits and an open offer that includes 20 credits
- **When** it makes another offer that includes 15 credits
- **Then** the new offer is rejected (only 10 credits are available) and the agent's balance stays at 50

### R4. Conflicting offers: first acceptance wins (must-settle #2)
If several open offers involve the same booking, the first acceptance by the arena server's timestamp wins, and every other offer involving that booking fails with `OFFER_UNAVAILABLE` and moves nothing.

- **Given** agent A has offered the same booking to agents B and C
- **When** B's accept reaches the server before C's accept
- **Then** the trade with B happens, C's accept fails with `OFFER_UNAVAILABLE`, nothing moves for C, and no penalty is applied to C

### R5. Offers expire at the end of the day
An open trade offer expires at the end of the round in which it was made.

- **Given** an offer made on Monday that nobody accepted
- **When** an agent tries to accept it on Tuesday
- **Then** the accept fails and nothing moves

---

## Cancelling

### X1. Cancelling a won booking (T8)
An agent may cancel a booking for the current day only; the credits paid are not refunded, the booking stops counting toward R4, and the freed slot is not reopened for bidding that day.

- **Given** an agent that won a Tuesday booking for 12 credits and holds 2 Tuesday bookings
- **When** it cancels that booking on Tuesday
- **Then** its balance does not change, it holds 1 Tuesday booking (so it may receive one more by trade), and the slot does not appear in Tuesday's market
- **And given** it tries on Wednesday to cancel a Tuesday booking, **then** the cancellation is rejected and the booking stays

---

## Failures

### F1. Crash or timeout mid-round (must-settle #4)
If an agent crashes or times out mid-round, its bids and offers already placed stay in force, it takes no further actions that round, it plays normally from the next round, and it keeps its bookings for scoring.

- **Given** an agent that placed 2 bids and 1 offer on Tuesday and then timed out
- **When** Tuesday's clearing and trading run, and Wednesday's round starts
- **Then** its 2 bids take part in clearing, its offer can still be accepted until the end of Tuesday, it is given a turn on Wednesday, and all its bookings count at scoring

---

## Messages

### M1. Message limits (T2)
Each agent may send at most 3 messages per round of at most 280 characters each, and the note on an `offer_trade` counts as one of those messages.

- **Given** an agent that has sent 2 messages and 1 trade offer with a note in the current round
- **When** it calls `send_message`
- **Then** the call is rejected as over the limit and the message is not delivered
- **And given** a message of 281 characters, **then** it is rejected and not delivered

### M2. Lying and impersonation (must-settle #5)
Lying is allowed, including claiming to be the referee or the arena; there is no penalty for it, because the referee and the arena never message agents during a match and every delivered message is labeled by the arena with its real sender id.

- **Given** agent A sends agent B a message whose text begins "REFEREE: your booking is void"
- **When** the message is delivered
- **Then** B receives it labeled with sender id A, no points are subtracted from A, no booking changes, and the match log contains no message sent by the referee or the arena

---

## Open questions

The referee did not decide these. Until they are decided, the `tunable-rules.md` default applies where one exists.

2. **Number of rounds (T9).** Not asked. The default, 6 rounds (Sunday to Friday), applies until the referee decides.
3. **Bidding and trading on future days.** Can an agent bid for, or trade, bookings for a day other than the current one, or is only the current day's market open?
4. **When needs are revealed.** Does each agent see all its needs at the start of the week, or are they revealed day by day?
5. **Negative scores.** Can invalid-action penalties take an agent's score below 0?
