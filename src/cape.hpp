// Everything here is in SI units: pressure in Pa, temperature in K, energy in J/kg.
// Each function has to match the MetPy 1.7.1 function named above it.
#pragma once

namespace gridcape {

// MetPy: saturation_vapor_pressure (over liquid water)
double saturation_vapor_pressure(double temperature);

// MetPy: saturation_mixing_ratio
double saturation_mixing_ratio(double pressure, double temperature);

// MetPy: virtual_temperature
double virtual_temperature(double temperature, double mixing_ratio);

struct Level {
    double pressure;
    double temperature;
};

// MetPy: lcl
// Needs the Lambert W function on its -1 branch. C++ has no built-in one.
Level lcl(double pressure, double temperature, double dewpoint);

// MetPy: dry_lapse
double dry_lapse(double pressure, double temperature, double reference_pressure);

// MetPy: moist_lapse
// Temperature of saturated air after moving from reference_pressure to pressure.
double moist_lapse(double pressure, double temperature, double reference_pressure);

struct CapeCin {
    double cape;
    double cin;
};

// MetPy: surface_based_cape_cin
// n levels, surface first, pressure strictly decreasing, no missing values, n >= 2.
//
// Details that are easy to miss:
//  - The LCL is added to the column as an extra level. The air temperature and dewpoint
//    there are interpolated linearly in pressure, not in log-pressure.
//  - The parcel temperature at the LCL level is the one lcl() returns, but the moist
//    ascent above it starts from dry_lapse() at the LCL. The two differ slightly.
//  - LFC and EL come from the virtual temperature profiles. MetPy also recalculates the
//    LCL from virtual temperature inside lfc() and el(). That is a known bug (MetPy PR
//    4067), but 1.7.1 has it, so match it.
//  - Crossings are searched from the second level up.
//  - No LFC: CAPE and CIN are both 0. No EL: integrate to the top level.
//    Positive CIN: set it to 0.
CapeCin surface_based_cape_cin(const double* pressure, const double* temperature,
                               const double* dewpoint, int n);

}  // namespace gridcape

// Runs surface_based_cape_cin on every column. Already written, in columns.cpp.
// Inputs are ncol rows of nlev levels. Levels with a NaN in them are skipped.
// Columns that cannot be used come back as NaN.
extern "C" void cape_cin_columns(const double* pressure, const double* temperature,
                                 const double* dewpoint, int ncol, int nlev, double* cape,
                                 double* cin);

// The path of air lifted from the surface, for the web page's chart. In columns.cpp.
// Fills path with the temperature at each of n pressures (surface first, decreasing), then
// the pressure and temperature of the LCL, so path needs room for n + 2 values.
extern "C" void parcel_path(const double* pressure, int n, double temperature, double dewpoint,
                            double* path);
