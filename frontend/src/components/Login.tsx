import { useState, type FormEvent } from 'react'
import logoUrl from '../assets/uci-health-logo.png'
import { login } from '../api'

type LoginProps = {
  onSignedIn: () => void
}

export function Login({ onSignedIn }: LoginProps) {
  const [passcode, setPasscode] = useState('')
  const [showPasscode, setShowPasscode] = useState(false)
  const [isChecking, setIsChecking] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!passcode.trim() || isChecking) return
    setIsChecking(true)
    setError('')
    try {
      if (await login(passcode)) {
        onSignedIn()
        return
      }
      setError('Incorrect passcode.')
      setPasscode('')
    } catch {
      setError('Could not reach the server. Try again.')
    } finally {
      setIsChecking(false)
    }
  }

  return (
    <div className="login-page">
      <main className="login-card" aria-labelledby="login-heading">
        <div className="login-banner">
          <img src={logoUrl} alt="UCI Health" />
        </div>
        <form className="login-body" onSubmit={submit}>
          <div className="section-eyebrow">Authorized access</div>
          <h1 id="login-heading">Trauma Guidelines Co-Pilot</h1>
          <p className="login-intro">Enter the team passcode to search the EAST practice management guidelines.</p>
          <label className="field-label" htmlFor="passcode-input">
            Passcode
          </label>
          <input
            id="passcode-input"
            className="login-input"
            type={showPasscode ? 'text' : 'password'}
            value={passcode}
            onChange={(event) => setPasscode(event.target.value)}
            autoComplete="current-password"
            autoFocus
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? 'login-error' : undefined}
          />
          <label className="login-show">
            <input type="checkbox" checked={showPasscode} onChange={(event) => setShowPasscode(event.target.checked)} />
            Show passcode
          </label>
          <button className="submit-button login-button" type="submit" disabled={isChecking || !passcode.trim()}>
            {isChecking ? 'Checking...' : 'Sign in'}
          </button>
          <div className="login-error" id="login-error" role="alert">
            {error}
          </div>
        </form>
      </main>
      <p className="login-footnote">
        Proof of concept. Answers are grounded in EAST guidelines and are not a substitute for clinical judgment.
      </p>
    </div>
  )
}
