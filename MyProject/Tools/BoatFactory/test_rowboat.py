"""Fast geometry checks. No Unreal installation required."""
from collections import Counter
from itertools import product
import unittest

from rowboat import Rowboat, cross, dot, sub


class RowboatTest(unittest.TestCase):
    def test_closed_solids(self):
        for dims in [(), *product((340, 460), (145, 185), (60, 80))]:
            boat = Rowboat(*dims)
            for generate in (boat.hull, boat.oar, boat.proxy):
                with self.subTest(recipe=boat, part=generate.__name__):
                    mesh = generate()
                    edges = Counter()
                    for (i, j, k), _ in mesh.triangles():
                        a, b, c = (mesh.points[index] for index in (i, j, k))
                        normal = cross(sub(b, a), sub(c, a))
                        self.assertGreater(dot(normal, normal), 1e-12)
                        edges.update(((i, j), (j, k), (k, i)))
                    for (i, j), count in edges.items():
                        self.assertEqual((count, edges[j, i]), (1, 1))

    def test_dimensions(self):
        for bad in (dict(length=0), dict(beam=186), dict(depth=59)):
            with self.assertRaises(ValueError):
                Rowboat(**bad)


if __name__ == "__main__":
    unittest.main()
