import styles from "./portal.module.css";

export default function CivicScene(){
 return <svg className={styles.scene} viewBox="0 0 510 278" aria-hidden="true" focusable="false">
  <defs>
   <pattern id="windows" width="12" height="16" patternUnits="userSpaceOnUse">
    <path d="M3 4h5v8H3z" fill="currentColor" opacity=".4"/>
   </pattern>
   <g id="tree">
    <path fill="#56b99f" d="M-18-36Q-20-65 0-78Q23-60 18-36Q18-15 0-14Q-19-16-18-36"/>
    <path d="M0 0v-57m0 25-11-10M0-42l9-9" stroke="#113957" strokeWidth="2" fill="none"/>
   </g>
   <g id="wing">
    <path d="M0 0h86v65H0z" fill="#f6dfba"/>
    <path d="M-4-6h94v8H-4zM0 53h86v4H0z" fill="#e8a355"/>
    {[8,28,48,68].map(x=><path key={x} transform={`translate(${x} 0)`} fill="#224969" d="M0 26V14a5 5 0 0 1 10 0v12zm0 24V38a5 5 0 0 1 10 0v12z"/>)}
   </g>
  </defs>
  <circle cx="326" cy="109" r="80" fill="#f9b862"/>
  <g stroke="#e1f2ff" fill="none" strokeLinecap="round" strokeWidth="2">
    <path className={styles.cloud} d="M48 81h106m-88-7q4-12 17-9 12-29 33-6 14-3 20 15M351 58h65m-50-6q8-18 22-7 8-1 13 7"/>
    <path d="M156 34q7-3 12 5 3-8 12-7m-44 21q5-3 10 4 3-7 10-5m273 36q6-4 11 3 5-8 12-5"/>
  </g>
  <path fill="#467ba2" d="M12 225v-60h29v-44h33v23h22V99h42v43h23v83zm327 0V124h33V99h38v55h12v-35h35v54h34v52z"/>
  <path fill="url(#windows)" d="M44 124h28v90H44zm54-21h38v109H98zm278 0h31v109h-31zm49 20h28v91h-28z"/>
  <use href="#wing" x="102" y="152"/><use href="#wing" x="322" y="152"/>
  <path fill="#fffcf2" d="M191 217v-91h128v91zM230 106V81a25 25 0 0 1 50 0v25z"/>
  <path fill="#db8850" d="M225 81q2-23 30-35 27 13 30 35zm30-53 3 22h-6z"/>
  <path fill="#244967" d="M201 145h108v71H201z"/>
  <path fill="#fffaf0" stroke="#deb983" strokeWidth="3" d="M178 131l77-39 77 39z"/>
  <circle cx="255" cy="116" r="9" stroke="#184165" strokeWidth="2" fill="none"/>
  <path d="M255 110v6l5 2" stroke="#184165" strokeWidth="2" fill="none"/>
  {[193,216,239,262,285,308].map(x=><path key={x} transform={`translate(${x} 0)`} fill="#fff9e9" d="M-3 142h17v6h-3v58h3v7H-3v-7h3v-58h-3z"/>)}
  <path fill="#ffe4ba" d="M181 132h148v10H181zm3 81h142v6H184zm-9 7h160v5H175z"/>
  {[47,82,125,388,429,466].map((x,i)=><use key={x} href="#tree" transform={`translate(${x} 225) scale(${i%2?1.1:.8})`}/>)}
  <path d="M3 226h501" stroke="#a7dbc8" strokeWidth="4"/>
  <path d="M18 250h467" stroke="white" opacity=".6" strokeDasharray="19 12"/>
  <g className={styles.bus}>
   <rect x="32" y="212" width="80" height="29" rx="5" fill="#f9f7ef"/>
   <path d="M32 231h80v6H32z" fill="#168568"/>
   {[37,51,65,79,96].map(x=><rect key={x} x={x} y="216" width="11" height="11" rx="1" fill="#194665"/>)}
   {[47,96].map(x=><circle key={x} cx={x} cy="241" r="5" fill="#fff" stroke="#132f48" strokeWidth="4"/>)}
  </g>
 </svg>
}
