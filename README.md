# European Car Specs Database (`car-specs-dataset`)

A structured, cleaned, and normalized automotive specifications dataset with a focus on European models. Data is organized hierarchically (`brand → model → generation → engineBadge → variants`) and partitioned by domain and brand for fast lazy loading in mobile, web, and backend applications.

## Repository Structure

```text
car-specs-dataset/
├── data/
│   ├── manifest.json              # Dataset summary stats & brand list
│   └── json/
│       ├── engines/               # 81 brand JSONs: model → generation → engineBadge → variants
│       ├── dimensions/            # 81 brand JSONs: model → generation → dimensions & body
│       └── chassis/               # 81 brand JSONs: model → generation → brakes, suspension, tires
├── .gitignore
└── README.md
```

## Key Features

- **81 brands & 1,335 models** — 100% coverage across all catalog entries (`0` missing models, `0` missing fuel types, `0` missing displacement values for non-EV variants).
- **Consistent generations** — unified across body styles (`B5–B10`, `E21–G20`, `W203–W206`, `Mk1–Mk8`), sorted newest-first.
- **Clean engine badges** — e.g. `2.0 TDI`, `1.5 dCi`, `1.2 TCe`, `320d`, ready for cascading UI dropdowns.
- **Structured tire sizes** — parsed into `{ width, aspectRatio, diameter, raw }` arrays sorted by diameter and width.
- **Per-brand partitioning** — each brand lives in its own pretty-printed JSON file (e.g. `audi.json`, `bmw.json`, `dacia.json`) for easy reading, diffing, and lazy loading.

## Schemas

### `data/json/engines/<brand>.json`
`model → generation → engineBadge → [EngineSpec]`
- Core fields: `name`, `hp`, `kw`, `cc`, `tq`, `fuel`, `cyl`, `gb`, `drv`, `y0`, `y1`, `euro`, `comb`, `city`, `hwy`, `co2`, `top`, `acc`, `tank`, `fsys`.

### `data/json/dimensions/<brand>.json`
`model → generation → Dimensions`
- Fields: `length`, `width`, `height`, `wheelbase`, `weight`, `bootSpace`, `numberOfSeats`, `numberOfDoors`, `vehicleType`, `manufacturingCountry`.

### `data/json/chassis/<brand>.json`
`model → generation → Chassis`
- Fields: `frontSuspension`, `rearSuspension`, `frontBrakes`, `rearBrakes`, `tires` (`[{ width, aspectRatio, diameter, raw }]`).

## Data Sources & Attribution

This dataset was cleaned, restructured, and enriched starting from public automotive data sources including:
- [`ilyasozkurt/automobile-models-and-specs`](https://github.com/ilyasozkurt/automobile-models-and-specs)
- [`gor3a/vehicle-makes-models`](https://github.com/gor3a/vehicle-makes-models) (ODbL)
- Manual/web-verified specifications for missing classic and EV brands/models (`Abarth`, `BYD`, `Rover`, `Triumph`, `Moskvitch`, `Trabant`, `Wartburg`, and selected European vans/models).

> Note: If publishing this repository publicly, review and comply with the licenses of the upstream datasets referenced above (including ODbL attribution and share-alike terms where applicable).
