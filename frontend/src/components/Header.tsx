import logoUrl from '../assets/uci-health-logo.png'

export function Header() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <div className="brand">
          <div>
            <div className="brand-name">Trauma Guidelines Co-Pilot</div>
            <div className="brand-subtitle">EAST practice management guidelines</div>
          </div>
        </div>
        <div className="header-logo-slot">
          <img src={logoUrl} alt="UCI Health" />
        </div>
      </div>
    </header>
  )
}
