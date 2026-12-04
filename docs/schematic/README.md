# Schematic and base-plate wiring

| File | What |
|---|---|
| `schematic.png`, `schematic.svg` | The whole circuit: 4 × AA + buck-boost power entry, the switched rails, the ESP32-C3 Super Mini with its pull and series resistors, the modules, the cord and the handset |
| `layout.png`, `layout.svg` | Top view of the base plate: where the battery holder, DC-DC module, SD module and protoboard sit, a suggested protoboard placement, and the wire runs to the parts in the body |
| `schematic.py`, `layout.py` | The scripts that draw them |

Pin map, part values and the reasons behind them: [`../phase1-hardware-validation.md`](../phase1-hardware-validation.md) §3–4 and §6. Build order and tests: [`../assembly.md`](../assembly.md).

## Regenerating

```sh
uv run --no-project --python 3.12 --with schemdraw --with matplotlib -- python docs/schematic/schematic.py
uv run --no-project --python 3.12 --with matplotlib -- python docs/schematic/layout.py
```

`layout.py` also prints the wire lengths. Its positions are copied from `design/cad/body_parts.py`; update them there and here together.
