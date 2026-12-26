export const categories = [
  ["road_damage", "Road damage", "Potholes, cracks and damaged road edges"],
  ["garbage", "Garbage dumping", "Waste piles and overflowing bins"],
  ["waterlogging", "Waterlogging", "Standing water on roads and footpaths"],
  ["open_drain", "Manholes & drains", "Broken covers and open drains"],
] as const;
export const steps = [
  [
    "Submit a report",
    "Choose a category, describe the issue and mark the location. Add a photo if it’s safe.",
  ],
  [
    "Follow the work",
    "Use your reference number to check the review, assignment and field updates.",
  ],
  [
    "Check the outcome",
    "Review the response and repair photos. Reopen the report if the problem remains.",
  ],
];
export const questions = [
  [
    "Who can use this portal?",
    "This is an academic demonstration for Kochi, Kerala. You can create a citizen account to try the reporting process. Reports here do not reach a government office.",
  ],
  [
    "Can I submit without a photo?",
    "Yes. If taking a photo would be unsafe, choose the safety option and briefly explain why. Keep people’s faces and private details out of photos.",
  ],
  [
    "How do I find my reference number?",
    "Sign in and open My reports. Select the report and use the copy button next to its reference number.",
  ],
  [
    "Can I report more than one issue?",
    "Choose the main category and describe each problem at the same location. The reviewing officer can record an outcome for each issue. Use separate reports for different locations.",
  ],
];
export const intentKey = "gg-start";
export function destination(role: string, home: string) {
  const intent = sessionStorage.getItem(intentKey);
  sessionStorage.removeItem(intentKey);
  if (role !== "citizen" || !intent) return home;
  if (intent === "file") return "/citizen/report";
  if (categories.some(([code]) => code === intent))
    return "/citizen/report?category=" + intent;
  if (/^GG-[A-Z0-9-]{4,29}$/.test(intent)) return "/citizen/reports/" + intent;
  return home;
}
