// These selectors only open a local exercise. They never create an API session.
export const roles = [
  {id:"officer", name:"Grievance officer", pass:"Officer@12345", task:"Review the report and choose the next step.", stage:"Under review", decisions:["Assign to field team","Request clarification"]},
  {id:"field", name:"Field officer", pass:"Field@12345", task:"Record a site visit. An officer must review completed work.", stage:"Assigned", decisions:["Send work for review","Flag access problem"]},
  {id:"senior", name:"Supervisor", pass:"Senior@12345", task:"Review the queue and record a follow-up.", stage:"Follow-up due", decisions:["Request progress update","Escalate to team lead"]},
  {id:"appeals", name:"Appellate officer", pass:"Appeals@12345", task:"Review the resident’s objection and record a reasoned decision.", stage:"Appeal received", decisions:["Return for inspection","Uphold decision"]},
  {id:"admin", name:"Administrator", pass:"Admin@12345", task:"Check the sample service directory and review its routing.", stage:"Routing review", decisions:["Confirm route","Flag for correction"]},
].map(r=>({...r,email:r.id+"@grievancegrid.test"}));

export const cases = [
  {title:"Missing drain cover",place:"Market Lane",team:"Drainage",detail:"A cover is missing beside the pedestrian crossing.",appeal:"The repair photo shows the opposite pavement."},
  {title:"Waste beside the library",place:"Park Road",team:"Sanitation",detail:"Bags have blocked the footpath for three days.",appeal:"Only the bin was emptied. Bags remain on the pavement."},
  {title:"Water across the road",place:"East Gate",team:"Stormwater",detail:"Standing water covers both lanes after rainfall.",appeal:"The water returned after the next shower."},
];
