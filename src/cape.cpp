#include "cape.hpp"

#include <cmath>

#include "constants.hpp"

namespace gridcape {

double saturation_vapor_pressure(double temperature) {
    //How much more heat liquid water holds than vapor -- a constant for intensive purposes
    const double heat_difference = Cp_l - Cp_v;

    //Energy required to evaporate water at the given temperature
    const double latent_heat = Lv - heat_difference * (temperature - T0);

    //Intermediate steps -- Can be reduced to a single line, but strewn out for
    //Readability sake
    const double pow = std::pow(T0 / temperature, heat_difference / Rv);
    const double exponent_top = (Lv / T0 - latent_heat / temperature) / Rv;
    const double exp = std::exp(exponent_top);
    
    
    return sat_pressure_0c * pow * exp;
}

double saturation_mixing_ratio(double pressure, double temperature) {
    const double vapor_pressure = saturation_vapor_pressure(temperature);

    if (vapor_pressure >= pressure) 
        return NAN;

    return epsilon * vapor_pressure / (pressure - vapor_pressure);
}

double virtual_temperature(double temperature, double mixing_ratio) {
    return temperature * (mixing_ratio + epsilon) / (epsilon * (1 + mixing_ratio));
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
