import sqlite3
import tempfile
from pathlib import Path
import unittest
from contextlib import closing
from seat_queue import connect, setup, apply, roster


class SeatTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        setup(self.db, 1)

    def test_seating_and_fifo(self):
        for key, status in [("ada","seated"),("bob","waiting"),("cam","waiting")]:
            self.assertEqual(apply(self.db,"join",key),status)
        self.assertEqual(apply(self.db,"cancel","ada"),"cancelled; promoted bob")
        self.assertEqual(roster(self.db),[("bob","seated"),("cam","waiting")])

    def test_duplicate_join_does_not_move_waiter(self):
        for key in ["ada","bob","cam","bob"]:
            apply(self.db,"join",key)
        self.assertEqual(apply(self.db,"cancel","ada"),"cancelled; promoted bob")

    def test_cancelling_waiter_does_not_promote(self):
        for key in ["ada","bob","cam"]:
            apply(self.db,"join",key)
        self.assertEqual(apply(self.db,"cancel","bob"),"cancelled")
        self.assertEqual(roster(self.db),[("ada","seated"),("cam","waiting")])

    def test_missing_and_invalid_are_noops(self):
        self.assertEqual(apply(self.db,"cancel","ada"),"not registered")
        with self.assertRaises(ValueError):
            apply(self.db,"join","A name")
        self.assertEqual(roster(self.db),[])

    def test_failed_promotion_rolls_back_cancellation(self):
        apply(self.db,"join","ada")
        apply(self.db,"join","bob")
        self.db.execute("CREATE TRIGGER refuse BEFORE UPDATE ON seats BEGIN SELECT RAISE(ABORT, 'test'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            apply(self.db,"cancel","ada")
        self.assertEqual(roster(self.db),[("ada","seated"),("bob","waiting")])

    def test_two_connections_observe_committed_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.db"
            with closing(connect(path)) as first, closing(connect(path)) as second:
                setup(first, 1)
                self.assertEqual(apply(first, "join", "ada"), "seated")
                self.assertEqual(apply(second, "join", "bob"), "waiting")
                self.assertEqual(apply(first, "cancel", "ada"), "cancelled; promoted bob")
                self.assertEqual(roster(second), [("bob", "seated")])

    def test_invalid_capacity_and_repeat_init(self):
        with closing(connect(":memory:")) as other:
            with self.assertRaises(ValueError):
                setup(other,0)
            setup(other,2)
            with self.assertRaises(ValueError):
                setup(other,1)
            self.assertEqual(apply(other,"join","ada"),"seated")
            self.assertEqual(apply(other,"join","bob"),"seated")
