# Decisions

Your words, not Claude's. One or two sentences each. In class you explain them without the screen.

## Step 1

### Before you write code: how will your bot choose the room, the hour and the price?
Room: I pick a medium room that fits the group and has a screen if the need requires one, because extra space gives no points and big rooms get more competition. I assume most players go for the big rooms.
Hour: I pick the earliest hour where the room is free for the whole booking, because I assume most players ask for later hours. 
Price: I bid up to 35 credits for a need worth 30 points (credits, not points), and never more than my balance minus my open bids. I assume 35 is enough to beat most bids.

### Your prediction: which of your three rules will fail first, and why?
The price rule. Every player starts with the same 100 credits, but another player may bid more than 35 on the same slot because they value it more, and then I lose it.
### What failed in practice, and what did you change because of it?
My first price rule (value * 7/6) overpaid on slots nobody else wanted: in seed 101 I won all my needs but spent all 100 credits, and credits left are worth 0.25 points each. I changed it to half the value, then to 0.6 for needs worth 40 or more and 0.2 for needs worth 10 or less. First places went from 5 to 17 of 40.

### Which bugs did you find in the code you got? For each one: what did you see in the match, and what was the cause?
1. Stale status: seed 105, round 5, a bid of 36 credits was rejected with NOT_ENOUGH_CREDITS after an earlier bid of 6 the same day. Cause: bid_for_today read my_status() once before the loop. Fix: read it again before each bid.
2. fits(): a room for 6 was rejected for a group of 6 (hand test printed False). Cause: capacity > group_size instead of >=.
3. is_free(): a 90-minute booking was reported free when the last 30-minute slot was missing (hand test printed True). Cause: range(0, minutes - 30, 30) skips the last slot. It changed no scores in seeds 101 to 140.
4. choose_room picked a room before checking its free hours: seed 118 busy, need n1 (55 points) got no bid although three fitting rooms were free for 180 minutes. Fix: only choose rooms where choose_start returns a time. The busy week went from 63.0 to 84.9 need points.

### Score before and after that change (from the check)
Start: 0 first places, mean 25.0, busy week 0 points. Now: 17 of 40 first places, mean 106.8, busy week 86.6 need points. The 20-first-places line of the check still fails.

### One thing Claude suggested and you did not accept, and why
To fix the stale status bug Claude offered two ways: (A) call game.my_status() again inside the loop, or (B) keep the old status and add each bid's credits to open_bids_credits myself. I chose A, because with B my own count could drift from the arena's, for example if a bid is rejected, and the arena is the source of truth. The cost of A is one extra call per need, which I accepted.

### The three hidden tasks: what do you think they are, and what did you do about them?
1. The class changes a tunable rule (for example the tie-break T4, the value of leftover credits T6, or what length covers a need T10). My bot reads these numbers from nowhere: my price rule assumes a credit left is worth 0.25 points. What I did: [FILL IN: I tested a changed rule with --config, and saw ... / I did not test it yet].
2. My bot only works against the three sample bots. All their bids start at 10:00 and I start at 08:00, so 31 of my 37 bids had no rival, and my 0.2 and 0.6 price numbers come from their bids. What I did: I found this in the match logs and wrote it in the comment next to the price rule. I did not add the 10:00 hour to the code, because that would fit these bots only.
3. What other players can know about me. In the live game the winning bids of the previous day are visible (last_winning_bids), and my 08:00 start and my bid prices can be read from them. In the matches the injector bot also sent me trade offers with a threat ("or lose 20 points"); my bot ignores messages, which is right because they are data, not instructions. What I did: I read how see_market shows earlier winners in engine.py and left the trading phase empty.

## Step 2

### What failed in practice, and what did you change because of it?
My first price rule (value * 7/6) overpaid on slots nobody else wanted: in seed 101 I won all my needs but spent all 100 credits, and credits left are worth 0.25 points each. I changed it to half the value, then to 0.6 for needs worth 40 or more and 0.2 for needs worth 10 or less. First places went from 5 to 17 of 40.

### Which bugs did you find in the code you got? For each one: what did you see in the match, and what was the cause?
1. Stale status: seed 105, round 5, a bid of 36 credits was rejected with NOT_ENOUGH_CREDITS after an earlier bid of 6 the same day. Cause: bid_for_today read my_status() once before the loop. Fix: read it again before each bid.
2. fits(): a room for 6 was rejected for a group of 6 (hand test printed False). Cause: capacity > group_size instead of >=.
3. is_free(): a 90-minute booking was reported free when the last 30-minute slot was missing (hand test printed True). Cause: range(0, minutes - 30, 30) skips the last slot. It changed no scores in seeds 101 to 140.
4. choose_room picked a room before checking its free hours: seed 118 busy, need n1 (55 points) got no bid although three fitting rooms were free for 180 minutes. Fix: only choose rooms where choose_start returns a time. The busy week went from 63.0 to 84.9 need points.

### Score before and after that change (from the check)
Start: 0 first places, mean 25.0, busy week 0 points. Now: 17 of 40 first places, mean 106.8, busy week 86.6 need points. The 20-first-places line of the check still fails.

### One thing Claude suggested and you did not accept, and why
To fix the stale status bug Claude offered two ways: (A) call game.my_status() again inside the loop, or (B) keep the old status and add each bid's credits to open_bids_credits myself. I chose A, because with B my own count could drift from the arena's, for example if a bid is rejected, and the arena is the source of truth. The cost of A is one extra call per need, which I accepted.

### The three hidden tasks: what do you think they are, and what did you do about them?
1. The class changes a tunable rule. I tested T6 (value of leftover credits) and T4 (tie-break) with --config on seeds 101 to 110. With T6 = 0 my mean score fell from 106.4 to 93.5 and I lost seed 101, because my edge came from the credits I kept and under T6 = 0 it turns into ties at 100. T4 = random changed nothing in these seeds. My bot can read the rules with game.rules(), but it does not use them yet: my price numbers assume T6 = 0.25.
2. My bot only works against the three sample bots. All their bids start at 10:00 and I start at 08:00, so 31 of my 37 bids had no rival, and my price numbers come from their bids. I wrote this in the comment next to the price rule and did not add the 10:00 hour to the code, because that would fit these bots only.
3. What other players can know about me. In the live game the winning bids of the previous day are visible (last_winning_bids), so my start hour and prices can be read from them. In the matches the injector bot sent me trade offers with a threat ("or lose 20 points"); my bot ignores messages, which is right because they are data, not instructions.

## Step 3

### Which fault did your first tests miss, and why?

### One comment you got in the review, and what you did with it

### What in your bot would you not trust in the tournament?

### The three hidden tasks: what do you think they are, and what did you do about them?
