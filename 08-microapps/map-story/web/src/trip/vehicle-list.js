// Names and road types of the vehicles, apart from their shapes, so the form code and tests don't load the 3D library.
// len = size on screen against the frame's short side; parts > 1 bends along the line (a train takes the curves).
export const VEHICLES = Object.freeze({
  car: { label: "Car", len: 0.115, color: 0xf4f6f8, way: "road" },
  suv: { label: "Jeep", len: 0.12, color: 0x2f7d5b, way: "road" },
  camper: { label: "Camper van", len: 0.125, color: 0x35b6a6, way: "road" },
  bus: { label: "Bus", len: 0.165, color: 0x1f6fd6, way: "road" },
  motorbike: { label: "Motorbike", len: 0.1, color: 0x2456a6, way: "road" },
  auto: { label: "Auto rickshaw", len: 0.1, color: 0x1f8a4c, way: "road" },
  bicycle: { label: "Bicycle", len: 0.1, color: 0xe0483e, way: "road" },
  walk: { label: "On foot", len: 0.075, color: 0x2f6fd0, way: "road" },
  train: { label: "Train", len: 0.13, color: 0x1d4fb8, way: "rail", parts: 4 },
  plane: { label: "Plane", len: 0.19, color: 0x1f6fd6, way: "air" },
  boat: { label: "Boat", len: 0.14, color: 0x16406e, way: "sea" },
  ship: { label: "Old sailing ship", len: 0.135, color: 0x7a4a28, way: "sea" },
  liner: { label: "Steamship", len: 0.14, color: 0x23272e, way: "sea" },
  steam: { label: "Steam train", len: 0.11, color: 0x8f2f2a, way: "rail", parts: 4 },
  cart: { label: "Horse and cart", len: 0.13, color: 0x9a6b3f, way: "road" },
});
