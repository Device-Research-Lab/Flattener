import unittest
from flattener.layout.geometry import select

class Routing(unittest.TestCase):
    def test_nested(self):
        parent=dict(label="picture",box=[0,200,500,800])
        child=dict(label="picture",box=[5,201,200,500])
        other=dict(label="picture",box=[0,900,500,1000])
        self.assertEqual(select([child,other,parent]),[parent,other])
