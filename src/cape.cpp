#include "cape.hpp"
#include <cmath>
#include <algorithm>
#include <vector>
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
    const Level cloud = lcl(*pressure, *temperature, *dewpoint);
    const double surface_mix = saturation_mixing_ratio(*pressure, *dewpoint);

    std::vector<double> ps, diff;

    auto add_row = [&](double p, double air_t, double air_td, double parcel_t, double parcel_mix){
        const double air_v = virtual_temperature(air_t, saturation_mixing_ratio(p, air_td));
        const double parcel_v = virtual_temperature(parcel_t, parcel_mix);
        ps.push_back(p);
        diff.push_back(parcel_v - air_v);
    };

    //Ground row
    add_row(pressure[0], temperature[0], dewpoint[0], temperature[0],  surface_mix);

    //Preparing for the main loop
    bool in_cloud = false;
    double last_temp;
    double last_pressure;

    for (int i{1}; i < n; ++i) {
        if (!in_cloud && pressure[i] <= cloud.pressure) {
            double f = (cloud.pressure - pressure[i-1]) / (pressure[i] - pressure[i-1]);
            double air_temp = temperature[i-1] + f * (temperature[i] - temperature[i-1]);
            double air_temp_dew = dewpoint[i-1] + f * (dewpoint[i] - dewpoint[i-1]);

            add_row(cloud.pressure, air_temp, air_temp_dew, cloud.temperature, saturation_mixing_ratio(cloud.pressure, cloud.temperature));

            in_cloud = true;
            last_pressure = cloud.pressure;
            last_temp = dry_lapse(cloud.pressure, temperature[0], pressure[0]);
        }

        double parcel_temp = 0;
        double parcel_mix = 0;

        if (in_cloud) {
            parcel_temp = moist_lapse(pressure[i], last_temp, last_pressure);
            parcel_mix = saturation_mixing_ratio(pressure[i], parcel_temp);

            last_pressure = pressure[i];
            last_temp = parcel_temp;
        }
        else {
            parcel_temp = dry_lapse(pressure[i], temperature[0], pressure[0]);
            parcel_mix = surface_mix;
        }

        add_row(pressure[i], temperature[i], dewpoint[i], parcel_temp, parcel_mix);
    }

    double start = lcl(pressure[0], virtual_temperature(temperature[0], surface_mix), dewpoint[0]).pressure;
    std::vector<double> xs, ys;
    double lfc = 0, last_up = 0, last_down = 0;
    bool warm_above = false;
    const int rows = static_cast<int>(ps.size());

    for (int i{}; i < rows; ++i) {
        xs.push_back(ps[i]);
        ys.push_back(diff[i]);

        if (ps[i] < start && diff[i] > 0) 
            warm_above = true;

        if (i == 0 || i == rows - 1)
            continue;

        if ((diff[i] > 0) == (diff[i+1] > 0))
            continue;

        double f = diff[i] / (diff[i] - diff[i+1]);
        double cross = std::exp(std::log(ps[i]) + f * (std::log(ps[i+1]) - std::log(ps[i])));
        xs.push_back(cross);
        ys.push_back(0);

        if (diff[i+1] > 0) {
            last_up = cross;
            if (lfc == 0 && cross < start)
                lfc = cross;
        }
        else {
            last_down = cross;
        }
    }

    if (lfc == 0) {
        if (last_up == 0) {
            if (warm_above) lfc = start;
        }
        else if (last_down <= start) {
            lfc = start;
        }
    }

    if (lfc == 0) 
        return {0,0};

    double el = ps.back();
    if (diff.back() <= 0 && last_down > 0 && last_down < start)
        el = last_down;

    double cape = 0;
    double cin = 0;
    for (int i{}; i < xs.size() - 1; ++i) {
        double area = Rd * (ys[i] + ys[i + 1]) / 2 * std::log(xs[i] / xs[i+1]);

        if (xs[i] <= lfc * 1.00001 && xs[i+1] >= el * .99999)
            cape += area;
        if (xs[i+1] >= lfc * .99999)
            cin += area;
    }
    return {cape, std::min(cin, 0.0)};



}


}  // namespace gridcape
