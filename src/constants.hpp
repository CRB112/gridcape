// MetPy 1.7.1's constants, copied from metpy.constants.nounit. A test checks they match.
#pragma once

namespace gridcape {

constexpr double Rd = 287.04749097718457;           // gas constant, dry air, J/kg/K
constexpr double Rv = 461.52311572606084;           // gas constant, water vapor, J/kg/K
constexpr double Cp_d = 1004.6662184201462;         // heat capacity, dry air, J/kg/K
constexpr double Cp_v = 1860.078011865639;          // heat capacity, water vapor, J/kg/K
constexpr double Cp_l = 4219.400000000001;          // heat capacity, liquid water, J/kg/K
constexpr double Lv = 2500840.0;                    // latent heat of vaporization at T0, J/kg
constexpr double T0 = 273.16;                       // triple point of water, K
constexpr double sat_pressure_0c = 611.2;           // saturation vapor pressure at T0, Pa
constexpr double epsilon = 0.6219569100577033;      // Rd / Rv
constexpr double kappa = 0.28571428571428564;       // Rd / Cp_d

}  // namespace gridcape
