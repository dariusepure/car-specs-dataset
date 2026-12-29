# European Car Specs Database (`car-specs-dataset`)

A structured, cleaned, and normalized automotive specifications dataset with a focus on European models. Each model lives in its own JSON file (`data/brands/<brand>/<model_slug>.json`) containing all its generations, manufacturing countries, dimensions, chassis, and engine specifications for fast lazy loading in mobile, web, and backend applications.

## Repository Structure

```text
car-specs-dataset/
├── data/
│   ├── manifest.json              # Dataset summary stats & brand list
│   ├── index.json                 # Fast lookup index: brand → [{ model, slug, path, generations }]
│   └── brands/
│       └── <brand>/               # 81 brand folders (e.g. audi/, bmw/, dacia/)
│           └── <model_slug>.json  # 1,341 model files (one JSON per model)
├── .gitignore
└── README.md
```

## Key Features

- **81 brands & 1,335 models** — 100% coverage across all catalog entries (`0` missing models, `0` missing fuel types, `0` missing displacement values for non-EV variants).
- **Consistent generations** — unified across body styles (`B5–B10`, `E21–G20`, `W203–W206`, `Mk1–Mk8`), sorted newest-first.
- **Clean engine badges** — e.g. `2.0 TDI`, `1.5 dCi`, `1.2 TCe`, `320d`, ready for cascading UI dropdowns.
- **Structured tire sizes** — parsed into `{ width, aspectRatio, diameter, raw }` arrays sorted by diameter and width.
- **Per-brand partitioning** — each brand lives in its own pretty-printed JSON file (e.g. `audi.json`, `bmw.json`, `dacia.json`) for easy reading, diffing, and lazy loading.

## Schema

### `data/brands/<brand>/<model_slug>.json`
```json
{
  "brand": "kia",
  "model": "Ceed",
  "generations": {
    "CD (Mk3) (2018+)": {
      "manufacturingCountries": ["Slovakia"],
      "enginePosition": "Front",
      "engineOrientation": "Transverse",
      "dimensions": {
        "length": "...",
        "width": "...",
        "height": "...",
        "wheelbase": "...",
        "weight": "...",
        "bootSpace": "...",
        "numberOfSeats": "...",
        "numberOfDoors": "...",
        "vehicleType": "..."
      },
      "chassis": {
        "frontSuspension": "...",
        "rearSuspension": "...",
        "frontBrakes": "...",
        "rearBrakes": "...",
        "tires": [{ "width": "...", "aspectRatio": "...", "diameter": "...", "raw": "..." }]
      },
      "engines": {
        "<engineBadge>": [{ "name": "...", "engineCode": "...", "hp": "...", "kw": "...", "cc": "...", "tq": "...", "fuel": "...", "cyl": "...", "gb": "...", "drv": "...", "y0": "...", "y1": "...", "euro": "...", "comb": "...", "city": "...", "hwy": "...", "co2": "...", "top": "...", "acc": "...", "tank": "...", "fsys": "..." }]
      }
    }
  }
}
```

### `data/index.json`
Maps each `brand` slug to an array of `{ model, slug, path, generations }` entries for instant lookup without scanning the filesystem.

## Data Sources & Attribution

This dataset was cleaned, restructured, and enriched starting from public automotive data sources including:
- [`ilyasozkurt/automobile-models-and-specs`](https://github.com/ilyasozkurt/automobile-models-and-specs)
- [`gor3a/vehicle-makes-models`](https://github.com/gor3a/vehicle-makes-models) (ODbL)
- Manual/web-verified specifications for missing classic and EV brands/models (`Abarth`, `BYD`, `Rover`, `Triumph`, `Moskvitch`, `Trabant`, `Wartburg`, and selected European vans/models).

> Note: If publishing this repository publicly, review and comply with the licenses of the upstream datasets referenced above (including ODbL attribution and share-alike terms where applicable).
