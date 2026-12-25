// The storm energy math. Work from top to bottom: each function uses the ones above it.
// See cape.hpp for what each one has to match, and constants.hpp for MetPy's constants.
#include "cape.hpp"

#include <cmath>

#include "constants.hpp"

namespace gridcape {

double saturation_vapor_pressure(double temperature) {
    return NAN;  // TODO
}

double saturation_mixing_ratio(double pressure, double temperature) {
    return NAN;  // TODO
}

double virtual_temperature(double temperature, double mixing_ratio) {
    return NAN;  // TODO
}

Level lcl(double pressure, double temperature, double dewpoint) {
    return {NAN, NAN};  // TODO
}

double dry_lapse(double pressure, double temperature, double reference_pressure) {
    return NAN;  // TODO
}

double moist_lapse(double pressure, double temperature, double reference_pressure) {
    return NAN;  // TODO
}

CapeCin surface_based_cape_cin(const double* pressure, const double* temperature,
                               const double* dewpoint, int n) {
    return {NAN, NAN};  // TODO
}

}  // namespace gridcape
