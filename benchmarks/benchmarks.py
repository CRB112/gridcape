import metpy.calc as mpcalc
import numpy as np
from metpy.units import units

import gridcape

P = np.array([1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 150, 100]) * 100.0
T = np.array([303, 297, 291, 281, 273, 263, 250, 233, 223, 214, 208, 205], dtype=float)
TD = np.array([296, 293, 287, 271, 258, 245, 232, 213, 203, 194, 188, 185], dtype=float)


class OneColumn:
    def time_gridcape(self):
        gridcape.cape_cin(P, T, TD)

    def time_metpy(self):
        mpcalc.surface_based_cape_cin(P * units.Pa, T * units.K, TD * units.K)


class Map:
    params = [100, 1000, 24341]  # 24341 is the size of the US map
    param_names = ["columns"]

    def setup(self, columns):
        shift = np.linspace(-15, 3, columns)[:, None]
        self.map = np.tile(P, (columns, 1)), T + shift, TD + shift

    def time_gridcape(self, columns):
        gridcape.cape_cin(*self.map)
