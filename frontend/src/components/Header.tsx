const logoFiles = import.meta.glob<string>('../assets/uci-health-logo.png', {
  eager: true,
  query: '?url',
  import: 'default',
})
const logoUrl = Object.values(logoFiles)[0]

export function Header() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
            <span />
          </div>
          <div>
            <div className="brand-name">Trauma Guidelines Co-Pilot</div>
            <div className="brand-subtitle">EAST practice management guidelines</div>
          </div>
        </div>
        {/* Add src/assets/uci-health-logo.png to fill this slot. */}
        <div className="header-logo-slot">
          {logoUrl && <img src={logoUrl} alt="UCI Health" />}
        </div>
      </div>
    </header>
  )
}
