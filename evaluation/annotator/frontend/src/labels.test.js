import assert from "node:assert/strict";
import { test } from "node:test";
import {
  addPoint, ghostsIn, mergePeople, movePoint, nearestGhost, project, removePoint, summary, unlinkPoint,
} from "./labels.js";

// View B is view A shifted 100 px to the right: a pure translation is a valid homography.
const shift = (dx) => [[1, 0, dx], [0, 1, 0], [0, 0, 1]];
const homographies = { "COUNT_A>COUNT_B": shift(100), "COUNT_B>COUNT_A": shift(-100) };
const size = [1920, 1080];

test("project applies the homography", () => {
  assert.deepEqual(project(shift(100), [10, 20]), [110, 20]);
});

test("a person labeled in A shows as a ghost in B, where they should be", () => {
  const [people] = addPoint([], "COUNT_A", [500, 300]);
  const ghosts = ghostsIn("COUNT_B", people, homographies, size);
  assert.equal(ghosts.length, 1);
  assert.deepEqual(ghosts[0].position, [600, 300]);
  assert.equal(ghostsIn("COUNT_A", people, homographies, size).length, 0);
});

test("ghosts outside the frame are dropped", () => {
  const [people] = addPoint([], "COUNT_A", [1900, 300]);
  assert.equal(ghostsIn("COUNT_B", people, homographies, size).length, 0);
});

test("a click near a ghost links; a far click does not", () => {
  const [people] = addPoint([], "COUNT_A", [500, 300]);
  const ghosts = ghostsIn("COUNT_B", people, homographies, size);
  assert.equal(nearestGhost(ghosts, [610, 305]).personId, 1);
  assert.equal(nearestGhost(ghosts, [700, 300]), null);
});

test("adding with a link fills that person; without one makes a new person", () => {
  let [people, id] = addPoint([], "COUNT_A", [500, 300]);
  [people, id] = addPoint(people, "COUNT_B", [601, 299], 1);
  assert.equal(id, 1);
  assert.equal(people.length, 1);
  [people, id] = addPoint(people, "COUNT_B", [900, 400], 1); // person 1 already has a point in B
  assert.equal(id, 2);
  assert.equal(people.length, 2);
});

test("unlink splits a point off, merge joins it back", () => {
  let [people] = addPoint([], "COUNT_A", [500, 300]);
  [people] = addPoint(people, "COUNT_B", [600, 300], 1);
  let newId;
  [people, newId] = unlinkPoint(people, 1, "COUNT_B");
  assert.equal(newId, 2);
  assert.deepEqual(Object.keys(people.find((p) => p.id === 1).points), ["COUNT_A"]);
  people = mergePeople(people, 1, 2);
  assert.equal(people.length, 1);
  assert.deepEqual(Object.keys(people[0].points).sort(), ["COUNT_A", "COUNT_B"]);
});

test("merge refuses two people seen in the same view", () => {
  let [people] = addPoint([], "COUNT_A", [500, 300]);
  [people] = addPoint(people, "COUNT_A", [800, 300]);
  assert.equal(mergePeople(people, 1, 2), null);
});

test("removing the last point removes the person; move rounds to 0.1 px", () => {
  let [people] = addPoint([], "COUNT_A", [500, 300]);
  people = movePoint(people, 1, "COUNT_A", [510.123, 299.987]);
  assert.deepEqual(people[0].points.COUNT_A, { x: 510.1, y: 300 });
  assert.equal(removePoint(people, 1, "COUNT_A").length, 0);
});

test("summary counts people once, however many views see them", () => {
  let [people] = addPoint([], "COUNT_A", [500, 300]);
  [people] = addPoint(people, "COUNT_B", [600, 300], 1);
  [people] = addPoint(people, "COUNT_B", [50, 50]);
  const totals = summary(people, ["COUNT_A"], ["COUNT_A", "COUNT_B"]);
  assert.equal(totals.people, 2);
  assert.equal(totals.singleView, 1);
  assert.deepEqual(totals.perView, { COUNT_A: 1, COUNT_B: 2 });
});
