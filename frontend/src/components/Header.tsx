import logoUrl from '../assets/uci-health-logo.png'

type HeaderProps = {
  onSignOut?: () => void
}

export function Header({ onSignOut }: HeaderProps) {
  return (
    <header className="site-header">
      <div className="header-inner">
        <div className="brand">
          <div>
            <div className="brand-name">Trauma Guidelines Co-Pilot</div>
            <div className="brand-subtitle">EAST practice management guidelines</div>
          </div>
        </div>
        <div className="header-actions">
          <div className="header-logo-slot">
            <img src={logoUrl} alt="UCI Health" />
          </div>
          {onSignOut && (
            <button className="sign-out-button" type="button" onClick={onSignOut}>
              Sign out
            </button>
          )}
        </div>
      </div>
    </header>
  )
}
