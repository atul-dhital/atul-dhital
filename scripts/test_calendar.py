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

class GraphicTests(unittest.TestCase):
    def test_dashboard(self):
        import dashboard
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from xml.etree import ElementTree as ET
        rows=[((date(2025,1,1)+timedelta(days=i)).isoformat(),i%7) for i in range(365)]
        with TemporaryDirectory() as temp, patch.object(dashboard,'ROOT',Path(temp)):
            folder=Path(temp)/'assets'
            folder.mkdir()
            dashboard.draw(rows,[])
            files=list(folder.glob('*.svg'))
            self.assertEqual(len(files),6)
            for f in files:
                ET.parse(f)
            trail=ET.parse(folder/'rhythm.svg').find('{http://www.w3.org/2000/svg}polyline')
            self.assertEqual(len(set(trail.attrib['points'].split())),84)
