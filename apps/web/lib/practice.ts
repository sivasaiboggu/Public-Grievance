// These aliases never create an API session. Only fictional cases belong here.
export const roles = [
  {
    id: "officer",
    name: "Grievance officer",
    pass: "Officer@12345",
    task: "Triage incoming reports and review completed field work.",
  },
  {
    id: "field",
    name: "Field officer",
    pass: "Field@12345",
    task: "Start a visit and send findings to the reviewing officer.",
  },
  {
    id: "senior",
    name: "Supervisor",
    pass: "Senior@12345",
    task: "Monitor service targets and follow up with teams.",
  },
  {
    id: "appeals",
    name: "Appellate officer",
    pass: "Appeals@12345",
    task: "Compare the original decision with the citizen’s objection.",
  },
  {
    id: "admin",
    name: "Administrator",
    pass: "Admin@12345",
    task: "Manage service targets and team routing for this exercise.",
  },
].map((r) => ({ ...r, email: r.id + "@grievancegrid.test" }));

export const services = ["Drain covers", "Waste collection", "Waterlogging"];
export const teams = ["Drainage", "Sanitation", "Stormwater"];
export const stages = {
  new: "New",
  assigned: "Assigned",
  visit: "Visit in progress",
  review: "Work to verify",
  appeal: "Appeal received",
  closed: "Closed",
};
export type Stage = keyof typeof stages;
export type Job = {
  title: string;
  place: string;
  detail: string;
  service: number;
  age: number;
  stage: Stage;
  team?: string;
  objection?: string;
  finding?: string;
  followUp?: string;
  history: string[];
};
export const initial: Job[] = [
  {
    title: "Missing drain cover",
    place: "Market Lane",
    service: 0,
    age: 6,
    stage: "new",
    detail: "The drain beside the pedestrian crossing has no cover.",
    history: [],
  },
  {
    title: "Waste beside the library",
    place: "Park Road",
    service: 1,
    age: 28,
    stage: "assigned",
    team: teams[1],
    detail: "Waste bags block the entrance to the library.",
    history: ["Officer assigned Sanitation to clear the entrance."],
  },
  {
    title: "Flooded underpass",
    place: "East Gate",
    service: 2,
    age: 51,
    stage: "appeal",
    team: teams[2],
    detail: "Both lanes are flooded.",
    finding: "Field team cleared the inlet and the officer closed the case.",
    objection: "The water returned after the next shower. One lane is still blocked.",
    history: ["Citizen appealed the closure."],
  },
  {
    title: "Blocked roadside inlet",
    place: "Ferry Road",
    service: 2,
    age: 14,
    stage: "review",
    team: teams[2],
    detail: "Silt is blocking the inlet near the ferry stop.",
    finding: "Silt removed. Water flows freely through the inlet.",
    history: ["Field visit submitted for officer review."],
  },
  {
    title: "Overflowing collection point",
    place: "North Square",
    service: 1,
    age: 9,
    stage: "new",
    detail: "The bin outside the market is full.",
    history: [],
  },
];
export type Route = { team: string; hours: number };
export type Exercise = { jobs: Job[]; routes: Route[]; changes: string[] };
export const seed: Exercise = {
  jobs: initial,
  routes: teams.map((team, i) => ({ team, hours: [12, 24, 48][i] })),
  changes: [],
};
export const storageKey = "gg-exercise-2";
