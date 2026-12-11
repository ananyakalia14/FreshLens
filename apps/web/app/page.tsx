export default function Home() {
  return (
    <div id="app" aria-busy="true">
      <div className="boot boot--loading" role="status">
        <div className="boot-brand">
          <img src="/fresh/logo.png" width="128" height="128" alt="FreshLens" fetchPriority="high"/>
        </div>
        <div className="loader-stage" aria-hidden="true">
          <div className="loader-orbit">
            <div className="loader-item" style={{ ["--i" as string]: 0 }}>
              <svg viewBox="0 0 80 80" className="loader-svg">
                <path d="M37 22c-2-9-9-14-14-14 3 6 6 11 9 15z" fill="#77c043"/>
                <path d="M43 22c2-10 9-15 14-15-3 7-6 12-9 16z" fill="#92d653"/>
                <path d="M40 23c0-10 3-17 0-20-3 3-3 11-1 20z" fill="#5da931"/>
                <ellipse cx="40" cy="46" rx="22" ry="23" fill="#e67e22"/>
                <path d="M40 23c-10 2-17 12-17 23s7 21 17 23c-6-4-9-13-9-23s3-19 9-23z" fill="#f39c12"/>
                <path d="M40 23c6 4 9 13 9 23s-3 19-9 23c10-2 17-12 17-23s-7-21-17-23z" fill="#d35400" opacity=".45"/>
                <path d="M36 69l-2 5m6-5v6m4-6l2 5" stroke="#8d6e63" strokeWidth="2" strokeLinecap="round"/>
              </svg>
            </div>
            <div className="loader-shadow" style={{ ["--i" as string]: 0 }}/>

            <div className="loader-item" style={{ ["--i" as string]: 1 }}>
              <svg viewBox="0 0 80 80" className="loader-svg">
                <path d="M40 22c0-7 2-12 6-15" stroke="#6d4c41" strokeWidth="3.5" strokeLinecap="round" fill="none"/>
                <path d="M42 18c8-9 21-8 23 0-7 5-16 6-23 0z" fill="#8bc34a"/>
                <path d="M40 25c-8-5-22-2-24 12-2 15 9 32 19 32 3 0 4-2 5-2s2 2 5 2c10 0 21-17 19-32-2-14-16-17-24-12z" fill="#ef4444"/>
                <path d="M25 32c-4 5-4 13-2 19" stroke="#fca5a5" strokeWidth="3.5" strokeLinecap="round" fill="none" opacity=".7"/>
              </svg>
            </div>
            <div className="loader-shadow" style={{ ["--i" as string]: 1 }}/>

            <div className="loader-item" style={{ ["--i" as string]: 2 }}>
              <svg viewBox="0 0 80 80" className="loader-svg">
                <rect x="24" y="25" width="32" height="44" rx="8" fill="#f8fafc" stroke="#cbd5e1" strokeWidth="2"/>
                <path d="M29 25l4-10h14l4 10z" fill="#f1f5f9" stroke="#cbd5e1" strokeWidth="2"/>
                <rect x="31" y="10" width="18" height="6" rx="2.5" fill="#38bdf8"/>
                <rect x="25" y="40" width="30" height="16" fill="#38bdf8"/>
                <text x="40" y="51" textAnchor="middle" fontSize="9.5" fontWeight="800" fill="#ffffff" fontFamily="Manrope,sans-serif">MILK</text>
              </svg>
            </div>
            <div className="loader-shadow" style={{ ["--i" as string]: 2 }}/>

            <div className="loader-item" style={{ ["--i" as string]: 3 }}>
              <svg viewBox="0 0 80 80" className="loader-svg">
                <circle cx="28" cy="34" r="9" fill="#ef4444"/>
                <circle cx="42" cy="31" r="10" fill="#f59e0b"/>
                <rect x="49" y="21" width="11" height="18" rx="3" fill="#38bdf8"/>
                <path d="M16 36h48l-6 27c-1 4-4 6-8 6H30c-4 0-7-2-8-6z" fill="#fde68a" stroke="#d97706" strokeWidth="2"/>
                <path d="M25 44v16m10-16v16m10-16v16m10-16v16" stroke="#d97706" strokeWidth="3" strokeLinecap="round" opacity=".55"/>
                <rect x="13" y="33" width="54" height="7" rx="3.5" fill="#2b5d37"/>
              </svg>
            </div>
            <div className="loader-shadow" style={{ ["--i" as string]: 3 }}/>

            <div className="loader-item" style={{ ["--i" as string]: 4 }}>
              <svg viewBox="0 0 80 80" className="loader-svg">
                <g transform="rotate(-24 40 40)">
                  <rect x="29" y="12" width="22" height="56" rx="11" fill="#f59e0b"/>
                  <path d="M33 25l14-4m-14 14l14-4m-14 14l14-4m-14 14l14-4" stroke="#b45309" strokeWidth="2.5" strokeLinecap="round"/>
                </g>
              </svg>
            </div>
            <div className="loader-shadow" style={{ ["--i" as string]: 4 }}/>

            <div className="loader-item" style={{ ["--i" as string]: 5 }}>
              <svg viewBox="0 0 80 80" className="loader-svg">
                <path d="M24 25h32l-4 40c0 3-3 5-6 5H34c-3 0-6-2-6-5z" fill="#fef3c7" stroke="#d97706" strokeWidth="1.5"/>
                <path d="M26 37h28l-2 17H28z" fill="#b45309" opacity=".75"/>
                <rect x="20" y="19" width="40" height="7" rx="3" fill="#78350f"/>
                <path d="M26 19l3-6h22l3 6z" fill="#92400e"/>
              </svg>
            </div>
            <div className="loader-shadow" style={{ ["--i" as string]: 5 }}/>
          </div>
        </div>
        <span className="boot-progress" aria-hidden="true"/>
        <span>Loading your retail workspace…</span>
      </div>
      <noscript>FreshLens requires JavaScript for the dashboard and camera workflow.</noscript>
    </div>
  );
}
