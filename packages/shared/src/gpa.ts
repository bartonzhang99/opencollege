export type GradedCourse = {
  readonly units: number;
  readonly gradePoints: number;
};

const GRADE_POINTS: Readonly<Record<string, number>> = {
  A: 4.0,
  "A-": 3.7,
  "B+": 3.3,
  B: 3.0,
  "B-": 2.7,
  "C+": 2.3,
  C: 2.0,
  "C-": 1.7,
  "D+": 1.3,
  D: 1.0,
  F: 0,
};

export function gradePointsFor(letter: string): number | null {
  const value = GRADE_POINTS[letter.trim().toUpperCase()];
  return value === undefined ? null : value;
}

export function weightedGpa(courses: readonly GradedCourse[]): number | null {
  let units = 0;
  let points = 0;
  for (const course of courses) {
    if (course.units <= 0) {
      continue;
    }
    units += course.units;
    points += course.units * course.gradePoints;
  }
  if (units === 0) {
    return null;
  }
  return Math.round((points / units) * 100) / 100;
}

export function remainingUnits(completed: number, required: number): number {
  return Math.max(0, required - completed);
}

export function meetsGpaFloor(gpa: number, floor: number): boolean {
  return gpa + 1e-9 >= floor;
}
