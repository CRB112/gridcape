// Connects the C++ to Python as gridcape._core. __init__.py checks the inputs first.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>

#include <stdexcept>

#include "cape.hpp"
#include "constants.hpp"

namespace py = pybind11;
using Array = py::array_t<double, py::array::c_style | py::array::forcecast>;

PYBIND11_MODULE(_core, m) {
    using namespace gridcape;

    // One function per step, so the tests can check each against MetPy.
    m.def("saturation_vapor_pressure", py::vectorize(saturation_vapor_pressure));
    m.def("saturation_mixing_ratio", py::vectorize(saturation_mixing_ratio));
    m.def("virtual_temperature", py::vectorize(virtual_temperature));
    m.def("dry_lapse", py::vectorize(dry_lapse));
    m.def("moist_lapse", py::vectorize(moist_lapse));
    m.def("lcl", [](double pressure, double temperature, double dewpoint) {
        const Level level = lcl(pressure, temperature, dewpoint);
        return py::make_tuple(level.pressure, level.temperature);
    });

    m.def("cape_cin_columns", [](const Array& p, const Array& t, const Array& td) {
        if (p.ndim() != 2 || t.ndim() != 2 || td.ndim() != 2 || p.shape(0) != t.shape(0) ||
            p.shape(0) != td.shape(0) || p.shape(1) != t.shape(1) || p.shape(1) != td.shape(1))
            throw std::invalid_argument("inputs must be 2D arrays of the same shape");
        const auto ncol = static_cast<int>(p.shape(0)), nlev = static_cast<int>(p.shape(1));
        py::array_t<double> cape(ncol), cin(ncol);
        const double *pp = p.data(), *tp = t.data(), *tdp = td.data();
        double *capep = cape.mutable_data(), *cinp = cin.mutable_data();
        {
            py::gil_scoped_release release;
            cape_cin_columns(pp, tp, tdp, ncol, nlev, capep, cinp);
        }
        return py::make_tuple(cape, cin);
    });

    py::dict c;
    c["Rd"] = Rd;
    c["Rv"] = Rv;
    c["Cp_d"] = Cp_d;
    c["Cp_v"] = Cp_v;
    c["Cp_l"] = Cp_l;
    c["Lv"] = Lv;
    c["T0"] = T0;
    c["sat_pressure_0c"] = sat_pressure_0c;
    c["epsilon"] = epsilon;
    c["kappa"] = kappa;
    m.attr("constants") = c;
}
