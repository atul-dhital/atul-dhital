import unittest
from datetime import date,timedelta
from dashboard import stats
class StreakTests(unittest.TestCase):
    def test_edges(self):
        rows=[((date(2025,1,1)+timedelta(days=i)).isoformat(),1) for i in range(365)]
        self.assertEqual(stats(rows)[1:],(365,365))
        rows[-1]=(rows[-1][0],0)
        self.assertEqual(stats(rows)[1:],(364,364))
        rows[-2]=(rows[-2][0],0)
        self.assertEqual(stats(rows)[1:],(0,363))
        with self.assertRaises(ValueError):
            stats(rows[1:])
