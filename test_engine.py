import os, tempfile, unittest
os.environ["DATABASE_PATH"] = os.path.join(tempfile.gettempdir(), "elite_cricket_test.db")
from database import init_db, connect
from match import create_match, set_players, submit_choice, get_match

class EngineTests(unittest.TestCase):
    def setUp(self):
        try: os.remove(os.environ["DATABASE_PATH"])
        except FileNotFoundError: pass
        init_db()
        create_match(-1001,"team",1,overs=1,balls_per_over=3)
        set_players(-1001,10,20)
    def test_secret_choices_then_run(self):
        a=submit_choice(-1001,10,4)
        self.assertFalse(a["resolved"])
        b=submit_choice(-1001,20,2)
        self.assertTrue(b["resolved"])
        self.assertEqual(b["score"],4)
        self.assertEqual(b["balls"],1)
    def test_equal_choices_wicket(self):
        submit_choice(-1001,10,3)
        r=submit_choice(-1001,20,3)
        self.assertTrue(r["wicket"])
        self.assertEqual(r["wickets"],1)
    def test_out_of_range_rejected(self):
        r=submit_choice(-1001,10,8)
        self.assertFalse(r["ok"])

if __name__=="__main__": unittest.main()
