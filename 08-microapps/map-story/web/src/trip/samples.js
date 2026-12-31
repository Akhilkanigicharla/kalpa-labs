// Ready trips a buyer can open and change. Places and points come from our own place index.
const go = (rows) =>
  rows.map(([name, lng, lat, cc, by, jump], i) => ({
    id: `d${i}`,
    name,
    lng,
    lat,
    cc,
    by: by || "car",
    ...(jump ? { jump: true } : {}),
  }));
export const SAMPLES = Object.freeze({
  south: {
    name: "Hyderabad to Dhanushkodi",
    about: "9 places by jeep, bus and train",
    trip: {
      title: "Hyderabad to Dhanushkodi",
      subtitle: "9 places, by road and rail",
      endTitle: "South India road trip",
      stops: go([
        ["Hyderabad", 78.4741, 17.3606, "IN"],
        ["Hampi", 76.46, 15.335, "IN", "suv"],
        ["Goa", 73.8282, 15.499, "IN", "suv"],
        ["Gokarna", 74.3184, 14.544, "IN", "motorbike"],
        ["Mysuru", 76.6554, 12.3052, "IN", "suv"],
        ["Ooty", 76.7031, 11.4127, "IN", "bus"],
        ["Madurai", 78.1198, 9.9252, "IN", "suv"],
        ["Rameswaram", 79.3126, 9.2845, "IN", "train"],
        ["Dhanushkodi", 79.4148, 9.1846, "IN", "auto"],
      ]),
    },
  },
});
