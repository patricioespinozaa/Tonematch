/* Measurements of the guitar drawn in 3D, an electric with the shape of an Ibanez GRX120SP.
   Millimetres. x runs along the strings, from the nut (0) to the bridge; y goes from the 6th
   string (negative) to the 1st; z comes out of the front of the body, whose face is z = 0.

   "Published" values come from the maker's specifications. "Photo" values were measured on
   photos of the front and the back, with the fret spacing as the ruler. "Assumed" ones could not be seen. */

export const STRINGS = 6;
export const FRETS = 22; // published
export const SCALE = 648; // published
export const NUT_WIDTH = 42; // published
export const LAST_FRET_WIDTH = 57; // published, at fret 22
export const BOARD_RADIUS = 305; // published
export const NECK_DEPTH = { first: 19.5, twelfth: 21.5 }; // published, with the fingerboard
export const BRIDGE_SPACING = 10.5; // published, between neighbouring strings
export const GAUGES = [0.009, 0.011, 0.016, 0.024, 0.032, 0.042]; // published, inches, 1st to 6th

export const NUT_MARGIN = 3.5; // assumed: from the edge of the nut to the outer strings
export const BOARD_TOP = 12; // assumed: height of the fingerboard over the body
export const BOARD_DEPTH = 6; // assumed
export const BOARD_END = 473; // photo
export const FRET_HEIGHT = 1.2; // assumed: "medium" frets
export const ACTION = { nut: 1.4, bridge: 5 }; // assumed: strings over the fingerboard's crown
export const BODY_DEPTH = 42; // assumed

export const SINGLE_DOTS = [3, 5, 7, 9, 15, 17, 19, 21]; // photo from 12 up, the rest is standard
export const DOUBLE_DOTS = [12]; // photo

/* Outline of the body, clockwise from the neck joint on the side of the 6th string. Photo. */
export const BODY_OUTLINE = [
  [394, -33], [407, -36], [418, -42], [427, -50], [431, -62], [427, -73], [418, -82], [405, -89],
  [388, -94], [370, -98], [351, -99.5], [338, -98], [331, -103], [331, -111], [342, -121],
  [351, -127], [361, -131.5], [380, -135], [394, -136], [408, -135], [427, -133], [446, -128],
  [465, -122], [484, -116], [503, -111.5], [522, -110], [541, -112.5], [560, -119.5], [579, -128],
  [598, -136], [617, -144.5], [636, -150.5], [655, -154], [669, -155], [683, -154], [702, -149],
  [721, -140], [740, -123], [759, -96], [768.5, -69], [776, -35], [779, 0], [776, 53], [768.5, 88],
  [759, 112.5], [749.5, 129], [730, 144.5], [711.5, 150.5], [692.5, 155], [664, 155], [645, 152],
  [626, 146], [607, 139], [588, 129], [569, 120], [550, 112.5], [541, 110.5], [531, 110],
  [512, 114], [493.5, 121], [474.5, 128], [455.5, 134], [441, 135], [427, 135], [417.5, 133],
  [408, 129], [399, 124], [393, 118], [394, 112.5], [408, 109], [417.5, 108], [427, 105.5],
  [436.5, 103], [446, 97], [455.5, 89], [463, 78], [465, 67], [463, 56], [455.5, 45], [446, 38],
  [436.5, 33], [425, 29],
];

export const PICKUPS = [
  { from: 480, to: 519, poles: 492 }, // photo
  { from: 583, to: 621, poles: 612.5 },
];
export const PICKUP_HALF_WIDTH = 35; // photo
export const BRIDGE = { from: 636, to: 676, halfWidth: 37 }; // photo
export const ARM = [[667, 41, 9], [660, 43, 18], [646, 48, 22], [597, 62, 24], [572, 65, 24], [514, 65, 24]]; // photo; heights assumed
export const KNOBS = [[620, 69.5], [666, 122.5]]; // photo
export const SELECTOR = { from: [575.5, 82], to: [605.5, 111] }; // photo
export const STRAP_BUTTONS = [{ at: [331, -107], out: [-1, 0] }, { at: [779, 0], out: [1, 0] }]; // photo
export const JACK = { at: [745, 134], out: [0.62, 0.78] }; // photo

/* The top is cut at an angle where the forearm rests: beyond the line from `from` to `to`, it goes
   down `slope` mm for each mm. Photo; slope assumed. */
export const FOREARM = { from: [638.6, -142.7], to: [769.8, -16.9], slope: 0.2 };

/* Back of the body. Photo. */
export const BACK_PLATE = { from: [542, -36], to: [689, 48] };
export const CAVITY_COVER = [[550, 91], [581, 60], [623, 60], [684, 128], [677, 139], [661, 140], [584, 117]];
export const NECK_SCREWS = [[400, -16], [426, 14], [447, -16], [447, 18]];

export const BOARD_PAST_NUT = 9; // photo: wood between the nut and the headstock

/* Headstock, with x measured from where the wood past the nut ends. Photo, except the depths and
   the tilt, which are assumed. The maker's logo is left out on purpose. */
export const HEAD = {
  depth: 14,
  drop: 5, // its face sits below the fingerboard
  tilt: 0.12, // radians, backwards
  outline: [
    [0, -20.7], [-6.3, -22.7], [-11.6, -27.2], [-15, -32.5], [-17, -36.5], [-19.3, -37.5],
    [-42.4, -30.9], [-66.5, -24.2], [-93.3, -17.1], [-120, -10], [-144.1, -3.2], [-167.5, 3.6],
    [-169.8, 5.9], [-168.5, 11], [-170.2, 17], [-174.9, 24.4], [-182.2, 31.7], [-182.6, 34.4],
    [-180, 36.1], [-166.8, 35.5], [-140.1, 33], [-106.6, 32.2], [-73.2, 33.3], [-46.4, 36.7],
    [-32, 38.8], [-29.7, 37.7], [-25, 33], [-17, 26], [-10.3, 22.3], [0, 20.6],
  ],
  posts: { first: [-30.4, -21.4], last: [-146, 11.4] }, // 6th string to 1st
  button: [-13.4, -22.7], // from each post to the middle of its button
  retainers: [[-33.7, -0.8], [-47.6, 13]],
};

export const COLORS = {
  body: 0x495559, // photo: gray metallic matte with a green tint
  board: 0x6b3a22, // photo: jatoba
  dots: 0xe9e4d6,
  chrome: 0xd5d8dc,
  steel: 0xb9bdc2,
  black: 0x101113,
  nut: 0x26272a, // photo
};
