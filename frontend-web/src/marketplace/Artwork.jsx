import React from 'react';

const shapes = {
  appliance: <><rect x="78" y="56" width="84" height="111" rx="24" fill="#315c86"/><rect x="88" y="88" width="64" height="64" rx="17" fill="#d5e8f6"/><rect x="108" y="97" width="25" height="7" rx="3" fill="#315c86"/><circle cx="105" cy="74" r="5" fill="#a5d8ff"/><path d="M119 74h22" stroke="#a5d8ff" strokeWidth="5"/></>,
  shirt: <><path d="M96 55l-39 24 17 29 18-10v68h60V98l16 10 17-29-39-24c-12 16-38 16-50 0z" fill="#567ab4"/><path d="M96 55c9 24 40 24 50 0" fill="none" stroke="#d8e7f7" strokeWidth="5"/><path d="M104 108h33" stroke="#abc5ec" strokeWidth="5"/></>,
  cosmetic: <><rect x="103" y="50" width="34" height="30" rx="5" fill="#315c86"/><rect x="89" y="78" width="62" height="91" rx="12" fill="#d7a1ae"/><rect x="97" y="106" width="46" height="37" rx="4" fill="#fff3ed"/><path d="M108 119h24m-20 10h16" stroke="#b36582" strokeWidth="3"/></>,
  fridge: <><rect x="78" y="40" width="84" height="132" rx="9" fill="#718ba8"/><rect x="84" y="46" width="72" height="45" rx="4" fill="#e5eef7"/><rect x="84" y="97" width="72" height="68" rx="4" fill="#cfdfef"/><path d="M94 59v17m0 34v22" stroke="#718ba8" strokeWidth="5" strokeLinecap="round"/></>,
  headphones: <><path d="M73 120v-11a47 47 0 0 1 94 0v11" fill="none" stroke="#28414d" strokeWidth="17"/><path d="M73 105a47 47 0 0 1 94 0" fill="none" stroke="#78939b" strokeWidth="6"/><rect x="61" y="108" width="38" height="51" rx="15" fill="#243d48"/><rect x="141" y="108" width="38" height="51" rx="15" fill="#243d48"/><rect x="80" y="114" width="16" height="40" rx="8" fill="#b8d0ca"/><rect x="144" y="114" width="16" height="40" rx="8" fill="#b8d0ca"/></>,
  keyboard: <g transform="rotate(-12 120 111)"><rect x="42" y="79" width="156" height="70" rx="12" fill="#4a526e"/><rect x="46" y="78" width="148" height="63" rx="9" fill="#efe8d9"/>{Array.from({length: 30}, (_, i) => <rect key={i} x={53 + i % 10 * 14} y={86 + Math.floor(i / 10) * 12} width="11" height="9" rx="2" fill={i % 7 === 0 ? '#8ba5ad' : '#fffaf0'}/>)}<rect x="84" y="122" width="69" height="9" rx="3" fill="#9aacc7"/></g>,
  bottle: <><rect x="101" y="50" width="38" height="25" rx="8" fill="#333e32"/><rect x="94" y="70" width="52" height="99" rx="16" fill="#7d8c63"/><path d="M104 88v59" stroke="#bec7a0" strokeWidth="4" strokeLinecap="round"/><circle cx="120" cy="118" r="10" fill="#d9d9ba"/></>,
  lamp: <><path d="M118 101v61m-31 2h64" stroke="#755c47" strokeWidth="9" strokeLinecap="round"/><path d="M95 56h49l25 52H70z" fill="#e8bd82"/><path d="M92 104h60" stroke="#fff0d0" strokeWidth="4" strokeLinecap="round"/></>,
  bag: <><path d="M98 92V76a22 22 0 0 1 44 0v16" fill="none" stroke="#a87161" strokeWidth="8"/><path d="M81 87h78l12 70a10 10 0 0 1-10 12H79a10 10 0 0 1-10-12z" fill="#cf9482"/><circle cx="120" cy="126" r="13" fill="#f8d2aa"/></>,
  speaker: <><rect x="68" y="68" width="104" height="88" rx="23" fill="#546177"/><circle cx="112" cy="112" r="25" fill="#303d54"/><circle cx="112" cy="112" r="16" fill="#75859a"/><circle cx="148" cy="94" r="7" fill="#becacb"/><path d="M143 130h12" stroke="#becacb" strokeWidth="4" strokeLinecap="round"/></>,
};

export default function Artwork({ variant = 'headphones', image }) {
  if (image) return <div className="mk-art" data-art={variant}><img src={image} alt="" /></div>;
  return <div className="mk-art" data-art={variant}>
    <svg viewBox="0 0 240 205" aria-hidden="true">
      <circle cx="120" cy="106" r="78" fill="white" opacity=".38"/>
      <circle cx="120" cy="106" r="91" fill="none" stroke="white" opacity=".55"/>
      <ellipse cx="120" cy="175" rx="61" ry="8" fill="#243c48" opacity=".12"/>
      {shapes[variant] || shapes.headphones}
    </svg>
  </div>;
}
