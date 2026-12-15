export function Logo() {
  return (
    <svg className="mark" width="35" height="35" viewBox="0 0 36 36" aria-hidden>
      <rect width="36" height="36" rx="10" fill="#72efbe" />
      <path
        d="M9 16a9.5 9.5 0 0 1 16-5l2 2m0-6v6h-6M27 20a9.5 9.5 0 0 1-16 5l-2-2m0 6v-6h6"
        stroke="#0e3732"
        strokeWidth="2.9"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
    </svg>
  );
}
export function Sheet() {
  return (
    <svg width="32" height="36" viewBox="0 0 32 36" aria-hidden>
      <path fill="#168057" d="M6 0h13l9 9v23a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3V3a3 3 0 0 1 3-3" />
      <path d="M19 0v7q0 2 2 2h7" fill="#96dcbf" />
      <path d="M9 15h13v12H9zM9 19h13M9 23h13M14 15v12" fill="none" stroke="#fff" strokeWidth="1.5" />
    </svg>
  );
}
export function Artwork() {
  return (
    <svg className="drawing" aria-hidden viewBox="0 0 410 288" fill="none">
      <defs>
        <pattern id="isogrid" width="76" height="42" patternUnits="userSpaceOnUse">
          <path d="M0 0L76 42M0 42L76 0" stroke="#46a68c" strokeWidth=".7" opacity=".24" />
        </pattern>
        <radialGradient id="fade">
          <stop offset="0.22" stopColor="white" />
          <stop offset="1" stopColor="white" stopOpacity="0" />
        </radialGradient>
        <mask id="g">
          <ellipse cx="210" cy="145" rx="260" ry="160" fill="url(#fade)" />
        </mask>
        <linearGradient id="edge">
          <stop stopColor="#128768" />
          <stop offset=".5" stopColor="#07533e" />
          <stop offset="1" stopColor="#0d7455" />
        </linearGradient>
        <linearGradient id="pad" x2=".7" y2="1">
          <stop stopColor="#7bf2bf" />
          <stop offset="1" stopColor="#15ac7a" />
        </linearGradient>
        <linearGradient id="paper" x2=".6" y2="1">
          <stop stopColor="#fff" />
          <stop offset="1" stopColor="#e5fff6" />
        </linearGradient>
        <filter id="sh" x="-50%" y="-70%" width="220%" height="260%">
          <feDropShadow dx="0" dy="12" stdDeviation="11" floodColor="#095640" floodOpacity=".2" />
        </filter>
      </defs>
      <rect width="410" height="288" fill="url(#isogrid)" mask="url(#g)" />
      <path
        stroke="#1a9b76"
        strokeDasharray="4 6"
        strokeLinecap="round"
        strokeWidth="1.5"
        d="M60 181l-30 17q-8 5 0 10l75 42q10 6 20 0l220-119q8-5 0-11l-76-44q-10-5-20 0l-35 19"
      />
      <g filter="url(#sh)">
        <path d="M59 173v11q0 6 8 10l121 67q10 6 21 0l140-78q8-4 8-11v-10" fill="url(#edge)" />
        <rect
          x="-5"
          y="-5"
          rx="13"
          width="184"
          height="162"
          fill="url(#pad)"
          transform="matrix(.88 -.49 .88 .49 65 173)"
        />
        <rect
          x="0"
          y="0"
          rx="12"
          width="174"
          height="152"
          fill="#a7e3cf"
          transform="matrix(.88 -.49 .88 .49 65 158)"
        />
        <rect
          x="0"
          y="0"
          rx="12"
          width="174"
          height="152"
          fill="#f5fff9"
          transform="matrix(.88 -.49 .88 .49 65 153)"
        />
      </g>
      <g transform="matrix(.88 -.49 .88 .49 65 136)" filter="url(#sh)">
        <rect width="174" height="152" rx="12" y="6" fill="#b6dccc" />
        <rect width="174" height="152" rx="12" fill="url(#paper)" />
        <path d="M0 30V12Q0 0 12 0H162Q174 0 174 12V30Z" fill="#087254" />
        {[15, 26, 37].map((x) => (
          <circle key={x} cx={x} cy="15" r="3.2" fill="#88e8bc" />
        ))}
        <path d="M15 44H159V137H15Z" fill="#e0f6ee" />
        <path d="M15 44H72V137H15Z" fill="#b6ebd5" />
        <path d="M14 66H160M14 90H160M14 113H160M72 43V138M116 43V138" stroke="white" strokeWidth="4" />
        <rect x="71" y="66" width="45" height="24" fill="#a1e8ce" stroke="#0b9765" strokeWidth="3" />
        <rect x="112" y="86" width="8" height="8" fill="#0b9765" />
      </g>
      <g transform="translate(297 94)" filter="url(#sh)">
        <ellipse rx="53" ry="54" cx="5" cy="2" fill="#064937" />
        <circle r="54" fill="#129569" />
        <circle r="46" fill="url(#paper)" />
        {Array.from({ length: 12 }, (_, i) => (
          <path
            key={i}
            transform={'rotate(' + i * 30 + ')'}
            d="M0 -37V-33"
            stroke="#549c84"
            strokeWidth="2.7"
            strokeLinecap="round"
          />
        ))}
        <path
          d="M0 -26V0L-20 11"
          stroke="#0b5141"
          strokeWidth="5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle r="4.5" fill="#19b17f" />
      </g>
      <g transform="translate(94 107)" filter="url(#sh)">
        <circle r="24" cy="3" fill="#0b7652" />
        <circle r="24" fill="#27c68b" stroke="#a7ffda" strokeWidth="1.8" />
        <path
          d="M-9 0l6 6L10 -7"
          stroke="white"
          strokeWidth="4.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </g>
      <path
        d="M173 39v16m-8-8h16M340 213v12m-6-6h12"
        stroke="#11996e"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <circle cx="66" cy="222" r="4" fill="#149d72" />
      <circle cx="375" cy="111" r="4.5" fill="#46bc91" />
    </svg>
  );
}
