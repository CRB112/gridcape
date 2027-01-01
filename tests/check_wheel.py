"""Check an installed gridcape against MetPy 1.7.1's saved answer. Needs only numpy.

The Release workflow runs this on every wheel, before anything is published.
"""

import gridcape

P = [100000, 92500, 85000, 70000, 60000, 50000, 40000, 30000, 25000, 20000, 15000, 10000]
T = [303, 297, 291, 281, 273, 263, 250, 233, 223, 214, 208, 205]
TD = [296, 293, 287, 271, 258, 245, 232, 213, 203, 194, 188, 185]
METPY = 4898.496107117896, -7.076644761181628

for name, ours, theirs in zip(("CAPE", "CIN"), gridcape.cape_cin(P, T, TD), METPY,
                              strict=True):
    print(f"{name}: gridcape {float(ours):.4f}, MetPy {theirs:.4f} J/kg")
    assert abs(ours - theirs) <= max(1, 0.01 * abs(theirs)), f"{name} is wrong"
