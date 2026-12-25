#include <cmath>
#include <vector>

#include "cape.hpp"

extern "C" void cape_cin_columns(const double* pressure, const double* temperature,
                                 const double* dewpoint, int ncol, int nlev, double* cape,
                                 double* cin) {
    std::vector<double> p, t, td;
    for (int c = 0; c < ncol; ++c) {
        p.clear();
        t.clear();
        td.clear();
        bool usable = true;
        for (int k = 0; k < nlev; ++k) {
            const long long i = static_cast<long long>(c) * nlev + k;
            if (std::isnan(pressure[i]) || std::isnan(temperature[i]) || std::isnan(dewpoint[i]))
                continue;
            if (!p.empty() && pressure[i] >= p.back()) usable = false;
            p.push_back(pressure[i]);
            t.push_back(temperature[i]);
            td.push_back(dewpoint[i]);
        }
        gridcape::CapeCin result{NAN, NAN};
        if (usable && p.size() >= 2)
            result = gridcape::surface_based_cape_cin(p.data(), t.data(), td.data(),
                                                      static_cast<int>(p.size()));
        cape[c] = result.cape;
        cin[c] = result.cin;
    }
}
