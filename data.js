const SYSTEMS = [
  {
    id: "telescope",
    label: "Telescope",
    tag: "mayall",
    subsystems: [
      { name: "Mirror and optics",           tag: "mayall" },
      { name: "Servos",                       tag: "mayall",  note: "Mayall, TCS" },
      { name: "PMTC",                         tag: "mayall",  note: "Mayall, PMTC and acorn" },
      { name: "MAPS",                         tag: "mayall",  note: "Mayall, MTC and acorn" },
      { name: "Fiber wraps and run",          tag: "desi" },
      { name: "Focal plane cooling",          tag: "desi" },
      { name: "Dry air",                      tag: "desi" },
      { name: "Counterweights",               tag: "mayall",  note: "PLC controlled" },
      { name: "Mirror covers",                tag: "mayall",  note: "PLC controlled" },
      { name: "E-stop system",                tag: "mayall",  note: "Linked into the PLC" },
      { name: "PLC and controls",             tag: "plc" },
      { name: "Fiberview cameras",            tag: "desi",    note: "In cass cage" },
      { name: "Hydraulics",                   tag: "mayall" },
      { name: "Pointing camera",              tag: "" },
      { name: "Cassegrain ramp",              tag: "plc",     note: "PLC only" },
      { name: "Mirror air circulation fans",  tag: "",        note: "Manual on console" }
    ]
  },
  {
    id: "focal-plane",
    label: "Focal Plane",
    tag: "desi",
    subsystems: [
      { name: "Calibration system",                      tag: "desi" },
      { name: "Hexapod",                                 tag: "desi" },
      { name: "FP Novec cooling",                        tag: "desi" },
      { name: "FPE",                                     tag: "desi" },
      { name: "Strain gages",                            tag: "desi" },
      { name: "Power AC through telescope to top ring",  tag: "mixed" },
      { name: "Networking",                              tag: "mixed", note: "Switches and cabling to top ring" }
    ]
  },
  {
    id: "dome",
    label: "Dome",
    tag: "mixed",
    subsystems: [
      { name: "Upper and lower shutters",       tag: "plc" },
      { name: "Dome rotation",                  tag: "plc",   note: "PLC/acorn" },
      { name: "Cranes",                         tag: "mixed", note: "Manual/PLC/acorn" },
      { name: "Windscreen",                     tag: "plc" },
      { name: "Slip rings",                     tag: "",      note: "N/A" },
      { name: "Temperature sensors",            tag: "",      note: "acorn/env" },
      { name: "Flat screen",                    tag: "",      note: "N/A" },
      { name: "Louvers",                        tag: "",      note: "Separate system, routed through acorn" },
      { name: "Air circulation fans and exhausts", tag: "" },
      { name: "High and low dome lights",       tag: "plc" }
    ]
  },
  {
    id: "shack",
    label: "Shack",
    tag: "desi",
    subsystems: [
      { name: "Clean room control and system",  tag: "desi" },
      { name: "Spectrographs",                  tag: "desi" }
    ]
  },
  {
    id: "building",
    label: "Building",
    tag: "mixed",
    subsystems: [
      { name: "Facility glycol" },
      { name: "Electricity" },
      { name: "Water and sewage" },
      { name: "Air" },
      { name: "Networking, communications, and phones" },
      { name: "Intercoms and cameras" },
      { name: "Mirror and instrument lift" },
      { name: "Mirror chamber" },
      { name: "G floor cranes" }
    ]
  },
  {
    id: "mirror-chamber",
    label: "Mirror Chamber",
    tag: "mayall",
    subsystems: []
  },
  {
    id: "supporting",
    label: "Supporting Systems",
    tag: "mixed",
    subsystems: [
      { name: "Environmental monitors" },
      { name: "Weather station systems",  note: "Catwalk, dome sensors, telescope, outside" },
      { name: "Particle counter" },
      { name: "All-sky camera" },
      { name: "DIMM" },
      { name: "Sky brightness monitor",  tag: "desi" },
      { name: "Dome cameras" }
    ]
  }
];
