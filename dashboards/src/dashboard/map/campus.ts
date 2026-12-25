// The street map, traced by hand from a map picture 980 x 785 px in size; positions are in its pixels.
import plans from './plans.json';

export type BuildingId = keyof typeof plans;
export type Place = 'campus' | BuildingId;
export type Point = readonly [number, number];
type Line = { width: number; points: Point[] };

/** Metres per pixel, from the lengths of both buildings on the plans and on the picture. */
export const SCALE = 0.165;
export const MIDDLE: Point = [540, 330];

/** `anchor` on the plan (metres) lies at `at` on the picture; `turn` is clockwise, in degrees.
 *  `floors` counts the floors we have plans of, not a survey of the building. */
export const BUILDINGS: Record<BuildingId, { name: string; short: string; floors: number; anchor: Point; at: Point; turn: number }> = {
  sbm: { name: 'SBM Building', short: 'SBM', floors: 2, anchor: [33, 26], at: [336, 140], turn: 13.4 },
  engg: { name: 'Engineering Building', short: 'Engineering', floors: 5, anchor: [19.5, 27.5], at: [652, 405], turn: 13.6 },
};
export const PLANS = plans;
export const PLACES = Object.keys(BUILDINGS) as BuildingId[];
/** Where a unit hangs: its building and floor. */
export const spotOf = (unit: string) => {
  for (const building of PLACES) {
    const i = plans[building].floors.findIndex(f => f.units.some(u => u.id === unit));
    if (i >= 0) return { building, floor: i + 1 };
  }
};

export const FIELD: Point[] = [[0, 160], [20, 141], [45, 138], [553, 256], [466, 700], [403, 722], [265, 681], [0, 627]];
export const PARKING: Point[] = [[662, 318], [702, 300], [760, 350], [900, 460], [652, 405]];
export const ROADS: Line[] = [
  { width: 24, points: [[-60, 170], [5, 130], [45, 124], [150, 146], [575, 250], [606, 250]] },
  { width: 24, points: [[566, 250], [520, 500], [486, 690], [455, 772]] },
  { width: 28, points: [[-120, 776], [450, 774], [700, 756], [1120, 722]] },
  { width: 24, points: [[606, 250], [560, 165], [512, 80], [478, 73], [430, 64], [408, 36], [428, 12]] },
  { width: 34, points: [[770, -70], [805, 0], [890, 165], [1010, 390], [1120, 590]] },
  { width: 22, points: [[525, 522], [640, 546], [690, 543]] },
];
export const LANES: Line[] = [
  { width: 20, points: [[612, 256], [690, 298], [790, 385], [848, 425]] },
  { width: 12, points: [[690, 294], [732, 288], [895, 172]] },
  { width: 20, points: [[868, 142], [838, 156], [804, 112], [772, 112], [726, 165], [733, 200], [765, 218], [800, 200], [840, 152]] },
  { width: 10, points: [[161, 10], [142, 132]] },
];
/** The turning circle in front of Engineering. */
export const CIRCLE = { at: [691, 543] as Point, outer: 34, inner: 12 };

/** The buildings around, as plain blocks with a made-up height in metres. */
export const BLOCKS: { height: number; points: Point[] }[] = [
  { height: 8, points: [[-60, 0], [158, 0], [146, 62], [122, 95], [-60, 55]] },
  { height: 7, points: [[172, 0], [350, 0], [240, 88], [172, 74]] },
  { height: 8, points: [[478, 0], [566, 0], [613, 110], [562, 150]] },
  { height: 9, points: [[566, 0], [782, 0], [795, 18], [660, 133], [600, 68]] },
  { height: 6, points: [[840, 0], [980, 0], [1060, 60], [1060, 260], [980, 230]] },
  { height: 5, points: [[655, 194], [676, 215], [641, 241], [632, 212]] },
  { height: 6, points: [[818, 217], [867, 262], [800, 325], [729, 296]] },
  { height: 6, points: [[908, 262], [975, 330], [980, 410], [950, 420], [842, 386], [858, 322]] },
  { height: 7, points: [[735, 521], [833, 541], [830, 557], [860, 563], [848, 623], [720, 596]] },
  { height: 11, points: [[537, 562], [642, 586], [638, 607], [712, 624], [716, 608], [862, 636], [866, 622], [904, 631], [886, 710], [763, 684], [758, 709], [601, 675], [593, 711], [509, 692]] },
  { height: 9, points: [[952, 447], [1040, 465], [1000, 708], [890, 698]] },
  { height: 6, points: [[-60, 620], [55, 640], [44, 704], [-60, 690]] },
];
