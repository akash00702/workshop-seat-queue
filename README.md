# Workshop Seat Queue

Python 3.9+ and standard-library SQLite. Seats are assigned up to a fixed capacity; an overflow joins a first-in-first-out waitlist. Cancelling a seated attendee promotes the oldest waiter in the same transaction. Joining twice preserves your spot. Use fictional attendee IDs only.

```sh
python3 -m unittest -v
# Use a new demo.db for this example.
python3 seat_queue.py demo.db init 1
python3 seat_queue.py demo.db join ada
python3 seat_queue.py demo.db join bob
python3 seat_queue.py demo.db cancel ada
python3 seat_queue.py demo.db show
```

The last command shows bob as seated. The CLI assumes an initialized database, and has no login, personal information, payments, or calendar features.

AI-assisted project.
