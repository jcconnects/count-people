// Pure label logic, with no React: projecting people between views and editing the list of people.
// Every edit returns a new array, so the app can keep the old one for undo.

// A new point this close (image px) to where an already-labeled person projects joins that person.
export const AUTO_LINK_RADIUS_PX = 30;

export function project(matrix, [x, y]) {
  const w = matrix[2][0] * x + matrix[2][1] * y + matrix[2][2];
  if (w <= 1e-9) return null; // the spot is behind the other view's camera
  return [(matrix[0][0] * x + matrix[0][1] * y + matrix[0][2]) / w,
          (matrix[1][0] * x + matrix[1][1] * y + matrix[1][2]) / w];
}

function insideImage(point, [width, height]) {
  return point !== null && point[0] >= 0 && point[0] < width && point[1] >= 0 && point[1] < height;
}

// Where a person should appear in `view`: the mean of the projections of their points in other views.
export function expectedPosition(person, view, homographies) {
  const projections = Object.entries(person.points)
    .filter(([source]) => source !== view && homographies[`${source}>${view}`])
    .map(([source, point]) => project(homographies[`${source}>${view}`], [point.x, point.y]))
    .filter((point) => point !== null);
  if (projections.length === 0) return null;
  return [projections.reduce((sum, p) => sum + p[0], 0) / projections.length,
          projections.reduce((sum, p) => sum + p[1], 0) / projections.length];
}

// People labeled in other views but not here, drawn where they should be in this view.
export function ghostsIn(view, people, homographies, imageSize) {
  return people
    .filter((person) => !person.points[view])
    .map((person) => ({ personId: person.id, position: expectedPosition(person, view, homographies) }))
    .filter((ghost) => insideImage(ghost.position, imageSize));
}

export function nearestGhost(ghosts, [x, y], radius = AUTO_LINK_RADIUS_PX) {
  let best = null;
  let bestDistance = radius;
  for (const ghost of ghosts) {
    const distance = Math.hypot(ghost.position[0] - x, ghost.position[1] - y);
    if (distance <= bestDistance) {
      best = ghost;
      bestDistance = distance;
    }
  }
  return best;
}

export function nextPersonId(people) {
  return people.reduce((max, person) => Math.max(max, person.id), 0) + 1;
}

const round = (value) => Math.round(value * 10) / 10;

function withPoint(person, view, [x, y]) {
  return { ...person, points: { ...person.points, [view]: { x: round(x), y: round(y) } } };
}

// Adds a point to `linkTo` (a person id) or, with null, as a new person. Returns [people, personId].
export function addPoint(people, view, position, linkTo = null) {
  if (linkTo !== null) {
    const target = people.find((person) => person.id === linkTo);
    if (target && !target.points[view]) {
      return [people.map((person) => (person.id === linkTo ? withPoint(person, view, position) : person)), linkTo];
    }
  }
  const id = nextPersonId(people);
  return [[...people, withPoint({ id, standing: false, uncertain: false, points: {} }, view, position)], id];
}

export function movePoint(people, personId, view, position) {
  return people.map((person) => (person.id === personId && person.points[view]
    ? withPoint(person, view, position) : person));
}

// Removes one point; a person left with no points disappears.
export function removePoint(people, personId, view) {
  return people
    .map((person) => {
      if (person.id !== personId) return person;
      const { [view]: _removed, ...points } = person.points;
      return { ...person, points };
    })
    .filter((person) => Object.keys(person.points).length > 0);
}

export function removePerson(people, personId) {
  return people.filter((person) => person.id !== personId);
}

// Splits this view's point off into a new person (a wrong automatic link). Returns [people, newId].
export function unlinkPoint(people, personId, view) {
  const person = people.find((p) => p.id === personId);
  if (!person || !person.points[view] || Object.keys(person.points).length < 2) return [people, personId];
  const id = nextPersonId(people);
  const point = person.points[view];
  return [[...removePoint(people, personId, view),
           { id, standing: person.standing, uncertain: person.uncertain, points: { [view]: point } }], id];
}

// Joins `sourceId` into `targetId`. Returns null when both have a point in the same view: then they
// are two different people, or one of the points is wrong and must be removed first.
export function mergePeople(people, targetId, sourceId) {
  const target = people.find((p) => p.id === targetId);
  const source = people.find((p) => p.id === sourceId);
  if (!target || !source || targetId === sourceId) return null;
  if (Object.keys(source.points).some((view) => target.points[view])) return null;
  const merged = {
    ...target,
    standing: target.standing || source.standing,
    uncertain: target.uncertain || source.uncertain,
    points: { ...target.points, ...source.points },
  };
  return people.filter((p) => p.id !== sourceId).map((p) => (p.id === targetId ? merged : p));
}

export function toggleFlag(people, personId, flag) {
  return people.map((person) => (person.id === personId ? { ...person, [flag]: !person[flag] } : person));
}

export function summary(people, viewsDone, views) {
  return {
    people: people.length,
    standing: people.filter((p) => p.standing).length,
    uncertain: people.filter((p) => p.uncertain).length,
    singleView: people.filter((p) => Object.keys(p.points).length === 1).length,
    viewsDone: viewsDone.length,
    views: views.length,
    perView: Object.fromEntries(views.map((view) => [view, people.filter((p) => p.points[view]).length])),
  };
}
