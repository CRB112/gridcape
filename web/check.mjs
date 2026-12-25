// Used by tests/test_map.py: columns in on stdin, CAPE and CIN out on stdout.
import { readFileSync } from "node:fs";
import { capeCin } from "./cape.mjs";

const columns = JSON.parse(readFileSync(0, "utf8"));
const flat = columns.map((v) => Float64Array.from(v.flat(), (x) => x ?? NaN));
const { cape, cin } = capeCin(...flat, columns[0][0].length);
console.log(JSON.stringify([[...cape], [...cin]]));
