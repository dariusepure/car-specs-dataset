# European Car Specs Database (`car-specs-dataset`)

A structured, normalized automotive specifications dataset with a focus on European models. Each model lives in its own JSON file (`data/brands/<brand>/<model_slug>.json`) containing all its generations, manufacturing countries, dimensions, chassis, tire sizes, and engine specifications.

## Dataset Overview

- **Brands:** 81
- **Models:** 1,341
- **Generations:** 2,543
- **Engine badges:** 9,843
- **Engine variants:** 20,401 (4,702 with `engineCode`)
- **Structured tire entries:** 3,540

## Repository Structure

```text
car-specs-dataset/
├── data/
│   ├── manifest.json              # Dataset summary stats & brand list
│   ├── index.json                 # Fast lookup index: brand → [{ model, slug, path, generations }]
│   ├── logos/                     # 81 transparent brand logos (<brand>.png)
│   └── brands/
│       └── <brand>/               # 81 brand folders
│           └── <model_slug>.json  # 1,341 model files (one JSON per model)
├── .gitignore
└── README.md
```

## Sources & Attribution

- Brand logos based on [`filippofilip95/car-logos-dataset`](https://github.com/filippofilip95/car-logos-dataset) (MIT License) — cleaned/transparent PNGs with custom emblems added for `Moskvitch` and `Trabant`. Brand logos remain trademarks of their respective owners.
- Automotive specifications base data from [`ilyasozkurt/automobile-models-and-specs`](https://github.com/ilyasozkurt/automobile-models-and-specs), extensively cleaned, normalized, and enriched.

## Normalized Enum Values

- **`fuel`:** `Petrol`, `Diesel`, `Electric`, `Hybrid`, `LPG`, `CNG`, `Hydrogen`
- **`drv`:** `FWD`, `RWD`, `AWD`
- **`gearboxType`:** `Manual`, `Automatic`, `CVT`, `DCT`, `AMT` (`gears` stored separately)
- **`cylinderLayout`:** `Inline`, `V`, `W`, `Boxer` (`numberOfCylinders` stored separately)
- **`aspiration`:** `Naturally Aspirated`, `Turbocharged`, `Supercharged`
- **`fsys`:** `Carburetor`, `Single Point Injection`, `Multi Point Injection`, `Direct Injection`, `Injection Pump`, `Pumpe Duse`, `Common Rail`
- **`enginePosition`:** `Front`, `Middle`, `Rear`
- **`engineLayout`:** `Transverse`, `Longitudinal`
- **`frontBrakes` / `rearBrakes`:** `Ventilated Discs`, `Solid Discs`, `Drums`, `Ceramic Discs`
- **`euro`:** `Non-Euro`, `Euro 1`, `Euro 2`, `Euro 3`, `Euro 4`, `Euro 5`, `Euro 6`

## Brands & Models (81 brands, 1,341 models)

### Abarth (`abarth`) — 6 models
124 Spider, 500, 595, 695, Punto, Ritmo

### Acura (`acura`) — 16 models
CL, EL, ILX, Integra, Legend, MDX, NSX, RDX, RL, RLX, RSX, TL, TLX, TSX, Vigor, ZDX

### Alfa Romeo (`alfa_romeo`) — 25 models
145, 146, 147, 155, 156, 159, 164, 166, 33, 4C, 75, 8C, 90, Alfasud, Alfetta, Brera, Giulia, Giulietta, GT, GTV, MiTo, Spider, Stelvio, SZ, Tonale

### Alpine (`alpine`) — 4 models
A110, A310, A610, V6

### Aston Martin (`aston_martin`) — 11 models
Cygnet, DB11, DB7, DB9, DBS, DBX, Rapide, V12 Vantage, V8 Vantage, Vanquish, Virage

### Audi (`audi`) — 49 models
100, 200, 50, 80, 90, A1, A2, A3, A4, A4 Allroad, A5, A6, A6 Allroad, A7, A8, e-tron, e-tron GT, Q2, Q3, Q4, Q5, Q7, Q8, Q8 e-tron, Quattro, R8, RS Q3, RS Q8, RS2, RS3, RS4, RS5, RS6, RS7, S1, S2, S3, S4, S5, S6, S7, S8, SQ2, SQ5, SQ7, SQ8, TT, TT RS, V8

### Bentley (`bentley`) — 10 models
Arnage, Azure, Bentayga, Brooklands, Continental, Continental GT, Eight, Flying Spur, Mulsanne, Turbo R

### BMW (`bmw`) — 42 models
1 Series, 1500, 1600, 1602, 1800, 2 Series, 2000, 2002, 2500, 2800, 3 Series, 3.0 CSL, 4 Series, 5 Series, 6 Series, 7 Series, 8 Series, i3, i4, i7, i8, iX, iX1, iX3, M1, M2, M3, M4, M5, M6, M8, X1, X2, X3, X4, X5, X6, X7, Z1, Z3, Z4, Z8

### Bugatti (`bugatti`) — 6 models
Centodieci, Chiron, Divo, EB110, Mistral, Veyron

### Buick (`buick`) — 16 models
Century, Enclave, Encore, Envision, LaCrosse, LeSabre, Lucerne, Park Avenue, Rainier, Regal, Rendezvous, Riviera, Roadmaster, Skylark, Terraza, Verano

### BYD (`byd`) — 10 models
ATTO 2, Atto 3, Dolphin, E6, F3, Han, Seal, Sealion 7, Shark, Tang

### Cadillac (`cadillac`) — 21 models
ATS, BLS, CT4, CT5, CT6, CTS, DeVille, DTS, Eldorado, ELR, Escalade, Fleetwood, Lyriq, Seville, SRX, STS, XLR, XT4, XT5, XT6, XTS

### Caterham (`caterham`) — 2 models
21, Seven

### Chevrolet (`chevrolet`) — 41 models
Astro, Avalanche, Aveo, Beretta, Blazer, Bolt, Camaro, Caprice, Captiva, Cavalier, Celebrity, Chevette, Colorado, Corsica, Corvette, Cruze, Epica, Equinox, Evanda, HHR, Impala, Kalos, Lacetti, Lumina, Malibu, Matiz, Monte Carlo, Nubira, Orlando, S-10, Silverado, Spark, Suburban, Tahoe, Tracker, TrailBlazer, Trans Sport, Traverse, Trax, Uplander, Volt

### Chrysler (`chrysler`) — 19 models
200, 300, 300C, 300M, Aspen, Concorde, Crossfire, Grand Voyager, LHS, Neon, New Yorker, Pacifica, PT Cruiser, Saratoga, Sebring, Stratus, Viper, Vision, Voyager

### Citroen (`citroen`) — 35 models
2CV, AMI, AX, Berlingo, BX, C-Crosser, C-Elysee, C-Zero, C1, C2, C3, C4, C5, C6, C8, CX, DS, DS3, DS4, DS5, Dyane, Evasion, GS, GSA, Jumper, Jumpy, Mehari, Nemo, Saxo, SpaceTourer, Visa, Xantia, XM, Xsara, ZX

### Cupra (`cupra`) — 6 models
Ateca, Born, Formentor, Leon, Tavascan, Terramar

### Dacia (`dacia`) — 25 models
1100, 1300, 1301, 1302, 1304, 1305, 1307, 1309, 1310, 1320, 1325 Liberta, 2000, 500 Lăstun, Dokker, Duster, Jogger, Lodgy, Logan, Logan MCV, Nova, Sandero, Sandero Stepway, Solenza, Spring, SupeRNova

### Daewoo (`daewoo`) — 18 models
Cielo, Damas, Espero, Evanda, Kalos, Korando, Lacetti, Lanos, Leganza, Lublin, Magnus, Matiz, Musso, Nexia, Nubira, Rezzo, Tacuma, Tico

### Daihatsu (`daihatsu`) — 13 models
Applause, Charade, Copen, Cuore, Feroza, Gran Move, Materia, Move, Rocky, Sirion, Terios, Trevis, YRV

### Dodge (`dodge`) — 17 models
Avenger, Caliber, Challenger, Charger, Dakota, Dart, Durango, Grand Caravan, Hornet, Journey, Magnum, Neon, Nitro, Ram, Stealth, Stratus, Viper

### DS (`ds`) — 5 models
DS 3, DS 4, DS 5, DS 7, DS 9

### Ferrari (`ferrari`) — 22 models
296 GTB, 360, 430, 456, 458, 488, 550, 575, 599, 612, 812, California, Enzo, F12, F8, FF, GTC4Lusso, LaFerrari, Portofino, Roma, SF90, Testarossa

### Fiat (`fiat`) — 46 models
124, 124 Spider, 126, 127, 128, 130, 131, 500, 500L, 500X, 600, 850, Albea, Argenta, Barchetta, Brava, Bravo, Cinquecento, Coupe, Croma, Doblo, Ducato, Fiorino, Freemont, Fullback, Idea, Linea, Marea, Multipla, Palio, Panda, Punto, Qubo, Regata, Ritmo, Scudo, Sedici, Seicento, Stilo, Strada, Talento, Tempra, Tipo, Ulysse, Uno, X1/9

### Ford (`ford`) — 39 models
B-Max, Bronco, C-Max, Capri, Cortina, Cougar, EcoSport, Edge, Escort, Excursion, Expedition, Explorer, F-150, F-250, Fiesta, Focus, Fusion, Galaxy, Granada, GT, Ka, Kuga, Maverick, Mondeo, Mustang, Mustang Mach-E, Orion, Probe, Puma, Ranger, S-Max, Scorpio, Sierra, StreetKa, Taunus, Thunderbird, Tourneo, Transit, Windstar

### Genesis (`genesis`) — 6 models
G70, G80, G90, GV60, GV70, GV80

### GMC (`gmc`) — 13 models
Acadia, Canyon, Envoy, Hummer EV, Jimmy, Safari, Savana, Sierra, Sonoma, Syclone, Terrain, Typhoon, Yukon

### Honda (`honda`) — 21 models
Accord, City, Civic, Concerto, CR-V, CR-X, CR-Z, Element, FR-V, HR-V, Insight, Integra, Jazz, Legend, Logo, NSX, Odyssey, Prelude, S2000, Shuttle, Stream

### Hummer (`hummer`) — 3 models
H1, H2, H3

### Hyundai (`hyundai`) — 36 models
Accent, Atos, Bayon, Coupe, Elantra, Galloper, Genesis, Getz, Grandeur, H-1, H-100, i10, i20, i30, i40, IONIQ, IONIQ 5, IONIQ 6, ix20, ix35, ix55, Kona, Lantra, Matrix, Pony, Santa Fe, Santamo, Scoupe, Sonata, Staria, Terracan, Trajet, Tucson, Veloster, Venue, XG

### Infiniti (`infiniti`) — 22 models
EX, FX, G, I, J, JX, M, Q, Q30, Q45, Q50, Q60, Q70, QX, QX30, QX4, QX50, QX55, QX56, QX60, QX70, QX80

### Isuzu (`isuzu`) — 3 models
D-Max, MU-X, Trooper

### Jaguar (`jaguar`) — 12 models
E-Pace, F-Pace, F-Type, I-Pace, S-Type, X-Type, XE, XF, XJ, XJR, XJS, XK

### Jeep (`jeep`) — 12 models
Avenger, Cherokee, CJ, Comanche, Commander, Compass, Gladiator, Grand Cherokee, Patriot, Renegade, Wagoneer, Wrangler

### Kia (`kia`) — 24 models
Carens, Carnival, Ceed, Cerato, EV6, EV9, Magentis, Niro, Opirus, Optima, Picanto, Pride, ProCeed, Retona, Rio, Sephia, Shuma, Sorento, Soul, Sportage, Stinger, Stonic, Venga, XCeed

### Koenigsegg (`koenigsegg`) — 9 models
Agera, CC, CC8S, CCR, CCX, Gemera, Jesko, One:1, Regera

### Lada (`lada`) — 19 models
110, 111, 112, 2101, 2102, 2103, 2104, 2105, 2106, 2107, Granta, Kalina, Largus, Niva, Priora, Riva, Samara, Vesta, XRAY

### Lamborghini (`lamborghini`) — 8 models
Aventador, Countach, Diablo, Gallardo, Huracan, Murcielago, Revuelto, Urus

### Lancia (`lancia`) — 12 models
Dedra, Delta, Kappa, Lybra, Musa, Phedra, Prisma, Thema, Thesis, Voyager, Ypsilon, Zeta

### Land Rover (`land_rover`) — 4 models
Defender, Discovery, Freelander, Range Rover

### Lexus (`lexus`) — 15 models
CT, ES, GS, GX, HS, IS, LC, LFA, LS, LX, NX, RC, RX, SC, UX

### Lincoln (`lincoln`) — 16 models
Aviator, Continental, Corsair, LS, Mark LT, Mark VII, Mark VIII, MKC, MKS, MKT, MKX, MKZ, Nautilus, Navigator, Town Car, Zephyr

### Lotus (`lotus`) — 11 models
Eclat, Elan, Electre, Elise, Elite, Emira, Esprit, Europa, Evija, Evora, Exige

### Lucid (`lucid`) — 1 models
Air

### Maserati (`maserati`) — 14 models
222, 3200 GT, Biturbo, Coupe, Ghibli, GranCabrio, GranSport, GranTurismo, Grecale, Levante, MC20, Quattroporte, Shamal, Spyder

### Maybach (`maybach`) — 4 models
57, 62, GLS, S-Class

### Mazda (`mazda`) — 29 models
2, 3, 323, 5, 6, 626, 929, B-Series, BT-50, CX-3, CX-30, CX-5, CX-60, CX-7, CX-80, CX-9, CX-90, Demio, MPV, MX-3, MX-30, MX-5, MX-6, Premacy, RX-7, RX-8, Tribute, Xedos 6, Xedos 9

### Mclaren (`mclaren`) — 14 models
540C, 570GT, 570S, 600LT, 650S, 675LT, 720S, 750S, 765LT, Artura, GT, MP4-12C, P1, Senna

### Mercedes-Benz (`mercedes_benz`) — 36 models
A-Class, AMG GT, B-Class, C-Class, Citan, CL, CLA, CLC, CLK, CLS, E-Class, EQA, EQB, EQC, EQE, EQS, EQV, G-Class, GL, GLA, GLB, GLC, GLE, GLK, GLS, M-Class, R-Class, S-Class, SL, SLC, SLK, V-Class, Vaneo, Viano, Vito, X-Class

### MG (`mg`) — 10 models
F, HS, MG3, MG4, MG5, MG6, TF, ZR, ZS, ZT

### MINI (`mini`) — 8 models
Clubman, Convertible, Countryman, Coupe, Hatch, One, Paceman, Roadster

### Mitsubishi (`mitsubishi`) — 18 models
3000 GT, ASX, Carisma, Colt, Eclipse, Eclipse Cross, Galant, Grandis, i-MiEV, L200, Lancer, Mirage, Outlander, Pajero, Santamo, Sigma, Space Star, Space Wagon

### Morgan (`morgan`) — 6 models
Aero 8, Plus 4, Plus 6, Plus 8, Roadster, Super 3

### Moskvitch (`moskvitch`) — 11 models
2137, 2140, 2141 (Aleko), 3, 3e, 401, 402, 403, 407, 408, 412

### Nissan (`nissan`) — 36 models
100NX, 200SX, 240SX, 280ZX, 300ZX, 350Z, 370Z, Almera, Ariya, Bluebird, Cube, GT-R, Interstar, Juke, Leaf, Maxima, Micra, Murano, Navara, Note, Pathfinder, Patrol, Pick Up, Pixo, Primera, Pulsar, Qashqai, Quest, Serena, Skyline, Sunny, Teana, Terrano, Tiida, X-Trail, Z

### Opel (`opel`) — 33 models
Adam, Agila, Ampera, Antara, Arena, Ascona, Astra, Calibra, Combo, Corsa, Crossland, Frontera, Grandland, GT, Insignia, Kadett, Karl, Manta, Meriva, Mokka, Monterey, Monza, Movano, Omega, Rekord, Senator, Signum, Sintra, Speedster, Tigra, Vectra, Vivaro, Zafira

### Pagani (`pagani`) — 3 models
Huayra, Utopia, Zonda

### Peugeot (`peugeot`) — 43 models
1007, 104, 106, 107, 108, 2008, 204, 205, 206, 207, 208, 3008, 301, 304, 305, 306, 307, 308, 309, 4007, 4008, 404, 405, 406, 407, 408, 5008, 504, 505, 508, 604, 605, 607, 806, 807, Bipper, Boxer, Expert, iOn, Partner, RCZ, Rifter, Traveller

### Polestar (`polestar`) — 4 models
1, 2, 3, 4

### Porsche (`porsche`) — 16 models
356, 911, 912, 914, 924, 928, 944, 959, 968, Boxster, Carrera GT, Cayenne, Cayman, Macan, Panamera, Taycan

### RAM (`ram`) — 3 models
1500, 2500, 3500

### Renault (`renault`) — 45 models
10, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 25, 30, 4, 5, 6, 8, 9, Arkana, Austral, Captur, Clio, Espace, Express, Fuego, Kadjar, Kangoo, Koleos, Laguna, Latitude, Master, Megane, Modus, Safrane, Scenic, Spider, Symbol, Talisman, Thalia, Trafic, Twingo, Twizy, Vel Satis, Wind, Zoe

### Rimac (`rimac`) — 2 models
Concept One, Nevera

### Rolls-Royce (`rolls_royce`) — 7 models
Corniche, Cullinan, Dawn, Ghost, Phantom, Spectre, Wraith

### Rover (`rover`) — 14 models
100, 200, 25, 400, 45, 600, 75, 800, CityRover, Commerce, Maestro, Metro, Montego, Streetwise

### Saab (`saab`) — 8 models
9-2X, 9-3, 9-4X, 9-5, 9-7X, 90, 900, 9000

### Seat (`seat`) — 16 models
Alhambra, Altea, Arona, Arosa, Ateca, Cordoba, Exeo, Ibiza, Inca, Leon, Malaga, Marbella, Mii, Taco, Tarraco, Toledo

### Skoda (`skoda`) — 16 models
105, 120, Citigo, Enyaq, Fabia, Favorit, Felicia, Kamiq, Karoq, Kodiaq, Octavia, Rapid, Roomster, Scala, Superb, Yeti

### Smart (`smart`) — 5 models
#1, #3, Forfour, Fortwo, Roadster

### Ssangyong (`ssangyong`) — 9 models
Actyon, Chairman, Korando, Kyron, Musso, Rexton, Rodius, Tivoli, XLV

### Subaru (`subaru`) — 12 models
BRZ, Forester, Impreza, Justy, Legacy, Levorg, Outback, Solterra, SVX, Vivio, WRX STI, XV

### Suzuki (`suzuki`) — 18 models
Across, Alto, Baleno, Carry, Celerio, Grand Vitara, Ignis, Jimny, Kizashi, Liana, S-Cross, Samurai, Splash, Swace, Swift, SX4, Vitara, Wagon R+

### Tesla (`tesla`) — 6 models
Cybertruck, Model 3, Model S, Model X, Model Y, Roadster

### Toyota (`toyota`) — 32 models
4Runner, Auris, Avensis, Aygo, bZ4X, C-HR, Camry, Carina, Celica, Corolla, Crown, GR Supra, GR86, Hiace, Highlander, Hilux, IQ, Land Cruiser, Mirai, MR2, Paseo, Picnic, Previa, Prius, Proace, RAV4, Starlet, Supra, Tercel, Urban Cruiser, Verso, Yaris

### Trabant (`trabant`) — 2 models
1.1, 601

### Triumph (`triumph`) — 5 models
Spitfire, Stag, TR6, TR7, TR8

### TVR (`tvr`) — 6 models
Cerbera, Chimaera, Griffith, Sagaris, Tamar, Tuscan

### Vauxhall (`vauxhall`) — 24 models
Adam, Agila, Ampera, Antara, Astra, Cascada, Cavalier, Combo, Corsa, Crossland, Frontera, Grandland, Insignia, Meriva, Mokka, Omega, Senator, Signum, Sintra, Speedster, Tigra, Vectra, Vivaro, Zafira

### Volkswagen (`volkswagen`) — 41 models
Amarok, Arteon, Beetle, Bora, Caddy, CC, Corrado, Crafter, Derby, Eos, Fox, Golf, Golf Plus, Golf Sportsvan, ID. Buzz, ID.3, ID.4, ID.5, ID.7, Iltis, Jetta, Karmann Ghia, Lupo, Multivan, New Beetle, Passat, Passat CC, Phaeton, Polo, Scirocco, Sharan, T-Cross, T-Roc, Taigo, Tiguan, Tiguan Allspace, Touareg, Touran, Transporter, Up!, Vento

### Volvo (`volvo`) — 29 models
240, 340, 440, 460, 480, 740, 760, 850, 940, 960, C30, C40, C70, EX30, EX90, S40, S60, S70, S80, S90, V40, V50, V60, V70, V90, XC40, XC60, XC70, XC90

### Wartburg (`wartburg`) — 5 models
1.3, 311, 312, 313, 353
