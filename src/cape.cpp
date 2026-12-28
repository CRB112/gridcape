#include "cape.hpp"

#include <cmath>

#include <algorithm>

#include "constants.hpp"

namespace gridcape {

//Helper functions
static double lampert_w(double x) {
    //Pick a starting number
    double w = std::log(-x) - std::log(-std::log(-x));

    //Make small incremental steps
    for (int i{}; i < 50; ++i) {
        const double e_w = std::exp(w);
        const double step = (w * e_w - x) / (e_w * (w + 1));
        w = w - step;
        if (std::abs(step) < 1e-13 * std::abs(w)) break;
    }
    return w;
}
static double moist_slope(double lnp, double temp) {
    const double r = saturation_mixing_ratio(std::exp(lnp), temp);

    const double top = Rd * temp + Lv * r;
    const double bottom = Cp_d + (Lv * Lv * r * epsilon) / (Rd * temp * temp);

    return top / bottom;

}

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
    const double mix = saturation_mixing_ratio(pressure, dewpoint);
    const double q = mix / (1 + mix);

    //Heat capacity / gas constant for THIS moist air
    const double k = (Cp_d + q * (Cp_v - Cp_d)) / (Rd + q * (Rv - Rd));
    //relative humidity - {0-1}
    const double rh = saturation_vapor_pressure(dewpoint) / saturation_vapor_pressure(temperature);

    const double heat_diff = Cp_l - Cp_v;
    const double a = k + heat_diff / Rv;
    const double b = -(Lv + heat_diff * T0) / (Rv * temperature);
    const double c = b / a;

    const double w = lampert_w(std::pow(rh, 1 / a) * c * std::exp(c));

    const double lcl_temp = c / w * temperature;
    const double lcl_pressure = pressure * std::pow(lcl_temp / temperature, k);

    return {lcl_pressure, lcl_temp};

}

double dry_lapse(double pressure, double temperature, double reference_pressure) {
    return temperature * std::pow(pressure / reference_pressure, kappa);
}

double moist_lapse(double pressure, double temperature, double reference_pressure) {    
    double x = std::log(reference_pressure);
    const double distance = std::log(pressure) - x;

    const int steps = std::max(1, static_cast<int>(std::round(std::abs(distance) / .02)));
    const double h = distance / steps;

    double t = temperature;
    for (int i{}; i < steps; ++i) {
        const double k1 = moist_slope(x, t);
        const double k2 = moist_slope(x + h/2, t + h/2 * k1);
        const double k3 = moist_slope(x + h/2, t + h/2 * k2);
        const double k4 = moist_slope(x + h, t + h * k3);
        
        t = t + h/6 * (k1 + 2*k2 + 2*k3 + k4);
        x += h;
    }
    return t;

}

CapeCin surface_based_cape_cin(const double* pressure, const double* temperature,
                               const double* dewpoint, int n) {
    return {NAN, NAN};  // TODO
}


}  // namespace gridcape
