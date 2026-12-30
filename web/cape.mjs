// The browser version of gridcape.cape_cin.
import load from "./gridcape.mjs";

const wasm = await load();

// Each input is a Float64Array of ncol * nlev values, in Pa and K, surface first.
export function capeCin(pressure, temperature, dewpoint, nlev) {
  const ncol = pressure.length / nlev;
  const start = wasm._malloc((3 * nlev + 2) * ncol * 8);
  if (!start) throw new Error("out of memory");
  try {
    const at = (values) => start + values * 8;
    [pressure, temperature, dewpoint].forEach((v, i) =>
      wasm.HEAPF64.set(v, at(i * pressure.length) / 8));
    const cape = at(3 * pressure.length), cin = cape + ncol * 8;
    wasm._cape_cin_columns(start, at(pressure.length), at(2 * pressure.length),
      ncol, nlev, cape, cin);
    const read = (p) => wasm.HEAPF64.slice(p / 8, p / 8 + ncol);
    return { cape: read(cape), cin: read(cin) };
  } finally {
    wasm._free(start);
  }
}

// Temperature of air lifted from the surface to each pressure (surface first), and its LCL.
export function parcelPath(pressure, temperature, dewpoint) {
  const n = pressure.length;
  const start = wasm._malloc((2 * n + 2) * 8);
  if (!start) throw new Error("out of memory");
  try {
    wasm.HEAPF64.set(pressure, start / 8);
    wasm._parcel_path(start, n, temperature, dewpoint, start + n * 8);
    const out = wasm.HEAPF64.slice(start / 8 + n, start / 8 + 2 * n + 2);
    return { path: out.slice(0, n), lcl: { pressure: out[n], temperature: out[n + 1] } };
  } finally {
    wasm._free(start);
  }
}
