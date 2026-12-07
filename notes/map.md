# roombook: code map

Notes on how the repo is organized, how a booking flows through the code, and where the code differs from the spec.
Line numbers are from commit `a77833c`.

## 1. Folder tree

```
roombook-py/
├── src/roombook/      the application code (see section 2)
│   ├── __init__.py
│   ├── models.py
│   ├── rules.py
│   ├── service.py
│   ├── store.py
│   └── cli.py
├── tests/             pytest tests
│   ├── conftest.py      shared test setup
│   ├── test_rules.py    tests for the booking rules
│   └── test_service.py  tests for BookingService, JsonStore and the CLI
├── data/              the "database": rooms.json (8 rooms) and bookings.json; never edit by hand
├── docs/
│   ├── specs/           0000-booking-rules.md, the written spec for rules R1–R5
│   ├── adr/             0001-json-file-storage.md, why the app stores data in JSON files
│   ├── issues/          workshop tasks: 001 back-to-back bug, 002 Friday hours bug
│   ├── arena/           the workshop's "arena" rules (core, tunable, decided)
│   └── architecture-*.png   the layer diagram shown in the README
├── checkpoints/       patches for catching up on session 2, applied with apply.sh
├── notes/             these notes
├── .github/workflows/ci.yml   GitHub Actions: runs ruff, then pytest (Python 3.12 only)
├── pyproject.toml     package settings, dev tools, the `roombook` command, ruff and pytest config
└── setup-report.txt   setup report
```

The README also mentions issues 003–004, `docs/specs/TEMPLATE.md` and `CLAUDE.md.example`, but this repo doesn't contain them yet.

## 2. What each module does

The layers are CLI → `BookingService` → rules and store. Each file only uses the files listed below it here.

### `models.py`: the data types (no logic)
- `Room` stores `id`, `name`, `capacity`, `floor` and `has_screen`. It can't be changed after it's created (`frozen=True`).
- `Booking` stores `id`, `room_id`, `student_id`, `start`, `end`, `group_size` and `cancelled`.
  - Shortcuts: `.day` gives the date (`models.py:28-30`) and `.minutes` gives the length (`models.py:32-34`).
  - `to_dict()` / `from_dict()` (`models.py:36-58`) turn a booking into a dictionary and back, for JSON. Times are written as `YYYY-MM-DDTHH:MM`.

### `rules.py`: the booking rules, as pure functions (no files, no state)
- `opening_hours(day)` returns 08:00–22:00, or `None` on Saturday (R1).
- `overlaps(a_start, a_end, b_start, b_end)` checks whether two time ranges overlap (R3).
- `validate_booking(booking, room, existing, group_size)` returns a list of error codes. An empty list means the booking is valid. Cancelled bookings are ignored.
- The limits are constants at the top of the file: `SLOT_MINUTES = 30`, `MIN_MINUTES = 30`, `MAX_MINUTES = 180`, `DAILY_LIMIT = 2`.

### `store.py`: storage
Two classes with the same three methods: `load_rooms`, `load_bookings` and `save_bookings`.
- `JsonStore` reads and writes `data/rooms.json` and `data/bookings.json`. The app uses it when you run it.
- `MemoryStore` keeps everything in memory, so tests never touch the real files.

### `service.py`: `BookingService`, where the app's behaviour lives
It's given a store and uses the rules.
- `create_booking` builds a booking with an 8-character id and validates it. If there are errors it raises `BookingError(codes)`. Otherwise it saves the booking.
- `cancel_booking` marks a booking as cancelled instead of deleting it.
- `list_bookings` returns a room's active bookings for one day, sorted by start time.
- `free_slots` tries every 30-minute start time in the day and keeps the ones with no overlap. It reuses `validate_booking`, so the overlap rule exists in one place only.
- `UnknownRoom` is raised when a room id doesn't exist.

### `cli.py`: the command line
- It uses `argparse` for the `rooms`, `list`, `free`, `book` and `cancel` commands.
- It creates a `JsonStore` (pointing at `data/` unless you pass `--data`), calls the service and prints the result.
- It turns error codes into readable messages using the `MESSAGES` dictionary, and exits with code 2 on errors.
- `pyproject.toml` connects this file's `main()` to the `roombook` command.

### `__init__.py`: the package's public face
It re-exports `Booking`, `Room`, `overlaps`, `validate_booking`, `BookingError` and `BookingService`, and sets `__version__ = "0.1.0"`.

## 3. The `book` command from start to save

Example command:

```
roombook book --room R101 --student 315000111 --start 2026-12-06T12:00 --end 2026-12-06T13:00 --group 3
```

### 0. Starting point
- `pyproject.toml:12` sets `roombook = "roombook.cli:main"`, so the `roombook` command calls `main()`.
- Running `python -m roombook.cli` instead goes through `cli.py:85-86`, which also calls `main()`.

### 1. Reading the arguments: `cli.py`
1. `main()` at `cli.py:50`.
2. `build_parser()` is called at `cli.py:51`, and its body is at `cli.py:22-47`. The `book` command's options are at `cli.py:38-43`. The global `--data` option is at `cli.py:24` and defaults to `"data"`.
3. `.parse_args(argv)` at `cli.py:51` fills in `args`. If an option is missing, argparse prints an error and exits here.

### 2. Setting up the objects: `cli.py:52`
4. `JsonStore(args.data)` runs `store.py:27-30`. It only stores the file paths and doesn't read anything yet.
5. `BookingService(store)` runs `service.py:23-24`.

### 3. Dispatch: `cli.py:53-71`
6. The `if/elif` chain reaches `elif args.cmd == "book":` at `cli.py:64`.
7. `datetime.fromisoformat(...)` at `cli.py:68-69` turns `--start` and `--end` into `datetime` objects.
8. `svc.create_booking(...)` is called at `cli.py:65-71`.

### 4. The service: `create_booking`, `service.py:37-60`
9. `self.room(room_id)` at `service.py:45`, with its body at `service.py:30-34`:
   - It calls `self.rooms()` (`service.py:27-28`), which calls `JsonStore.load_rooms()` (`store.py:32-34`). That reads `rooms.json` and creates a `Room(**r)` for each entry.
   - If no room matches the id, it raises `UnknownRoom` at `service.py:34`.
10. `self.store.load_bookings()` at `service.py:46` runs `store.py:36-40`:
    - If the file doesn't exist, it returns `[]` (`store.py:37-38`).
    - Otherwise it calls `Booking.from_dict` (`models.py:47-58`) for each entry.
11. `Booking(...)` at `service.py:47-54` builds the new booking with id `uuid.uuid4().hex[:8]` (`service.py:48`).
12. `validate_booking(booking, room, existing, group_size)` is called at `service.py:55`.

### 5. The rules: `validate_booking`, `rules.py:41-85`
Every check runs and adds its error code to `errors`, so you get all the problems at once rather than only the first.
- **R1** (`rules.py:52-59`): calls `opening_hours()` (`rules.py:25-29`). The booking must start and end on the same day and fit inside the hours, or it gets `OUTSIDE_HOURS`.
- **R2** (`rules.py:62-65`): uses `booking.minutes` to check the length is 30–180 minutes (`BAD_LENGTH`). It calls `_on_slot()` (`rules.py:37-38`) to check start and end are on :00 or :30 (`NOT_ON_SLOT`).
- `rules.py:67`: `active` keeps only bookings that aren't cancelled and aren't this same booking.
- **R3** (`rules.py:70-74`): calls `overlaps()` (`rules.py:32-34`) for each active booking in the same room. Any overlap gives `OVERLAP`.
- **R4** (`rules.py:77-79`): uses `b.day` to count the student's bookings that day. Two or more already gives `DAILY_LIMIT`.
- **R5** (`rules.py:82-83`): `size > room.capacity` gives `OVER_CAPACITY`.
- `rules.py:85`: returns `errors`.

### 6. Deciding and saving: `service.py:56-60`
13. If there are errors, `raise BookingError(errors)` at `service.py:57`. The class is at `service.py:12-15` and keeps the codes in `.codes`. Nothing is saved.
14. If there are none, `existing.append(booking)` at `service.py:58`.
15. `self.store.save_bookings(existing)` at `service.py:59` runs `store.py:42-46`:
    - It creates the `data` folder if it's missing, calls `to_dict()` on each booking, then runs `json.dumps(..., indent=2)`.
    - `write_text` at `store.py:46` writes the file. **This is the moment the booking is saved.** It rewrites the whole `bookings.json` file rather than adding one entry.
16. `return booking` at `service.py:60`.

### 7. Output: `cli.py`
- **Success:** `cli.py:72` prints `Booked: <id> | R101 | 06/12 12:00-13:00`, and `main` returns 0 at `cli.py:82`.
- **`BookingError`:** `cli.py:75-78` prints one line per code to stderr, using `MESSAGES` (`cli.py:12-19`), and returns 2.
- **`UnknownRoom`:** `cli.py:79-81` prints `no such room: ...` and returns 2.

### Things the trace shows
- **Bad dates crash with a traceback.** A malformed `--start` or `--end` raises a `ValueError` at `cli.py:68-69`, and `main` doesn't catch it.
- **Each `book` reads the data files three times.** `rooms.json` is read twice and `bookings.json` once.
- **Two bookings at the same moment can overwrite each other.** Bookings are loaded at `service.py:46` and saved at `service.py:59` with no file lock. If two commands run at once, the second save erases the first booking.

## 4. Spec vs. code (`docs/specs/0000-booking-rules.md`)

### Where each rule is implemented

| Rule | Spec line | Code | Matches the spec? |
| --- | --- | --- | --- |
| R1 Opening hours | 12 | `opening_hours()` `rules.py:25-29`, check at `rules.py:52-59` | ❌ No |
| R2 Length and :00/:30 slots | 13 | `rules.py:62-65`, `_on_slot()` `rules.py:37-38` | ✅ Yes |
| R3 No overlap | 14 | `overlaps()` `rules.py:32-34`, check at `rules.py:70-74` | ❌ No |
| R4 At most 2 bookings per student per day, across all rooms | 15 | `rules.py:77-79` | ✅ Yes |
| R5 Capacity | 16 | `rules.py:82-83` | ✅ Yes |
| Cancelled bookings don't count | 18 | `rules.py:67` | ✅ Yes |

### Mismatches

1. **R1: Friday is open until 22:00 instead of 14:00 (issue 002)**
   - The spec says Fri 08:00–14:00, but `opening_hours()` only special-cases Saturday. Friday ends up with the default 08:00–22:00 (`rules.py:29`).
   - The acceptance example on spec line 22, booking Friday 13:30–14:30, should give `OUTSIDE_HOURS` but is accepted.
   - The `free` command also offers Friday afternoon and evening slots.

2. **R3: back-to-back bookings count as overlapping (issue 001)**
   - The spec says 10:00–11:00 and 11:00–12:00 don't overlap, but `overlaps()` compares with `<=` (`rules.py:34`). Bookings that only touch at the edge count as overlapping.
   - The acceptance example on spec line 21 fails with `OVERLAP`.
   - The fix is strict `<` in both comparisons. The same bug hides back-to-back slots in `free`.

### Why the tests don't catch them
- `test_friday_morning_is_open` only checks a Friday morning, and nothing tests that Friday closes at 14:00.
- The overlap tests cover partial overlap, a gap and containment, but not bookings that touch at the edge.
- Of the four acceptance examples in the spec, two fail today (lines 21 and 22). The other two (daily limit, capacity) pass and are covered by `test_daily_limit_two_per_student` and `test_over_capacity`.
- CI only runs Python 3.12, so the declared minimum, 3.11, isn't tested.
