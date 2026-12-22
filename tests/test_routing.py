import unittest
from routing import select, bands

class Routing(unittest.TestCase):
    def test_nested(self):
        parent=dict(label="picture",box=[0,200,500,800])
        child=dict(label="picture",box=[5,201,200,500])
        other=dict(label="picture",box=[0,900,500,1000])
        self.assertEqual(select([child,other,parent]),[parent,other])

    def test_overlap(self):
        raw=[dict(label="formula",box=[0,y,200,y+50]) for y in (200,250)]
        with self.assertRaises(ValueError):
            bands({"1":dict(raw=raw)})
