import { useEffect, useState } from 'react'
import { ask, hasSession, logout, SignedOutError } from './api'
import { AnswerCard } from './components/AnswerCard'
import { Header } from './components/Header'
import { Login } from './components/Login'
import { QuestionForm } from './components/QuestionForm'
import { SourcesPanel } from './components/SourcesPanel'
import type { Answer, Step } from './types'

export default function App() {
  // null while the session check is in flight, so the login screen doesn't flash.
  const [signedIn, setSignedIn] = useState<boolean | null>(null)
  const [answer, setAnswer] = useState<Answer | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [selectedCitation, setSelectedCitation] = useState<number | null>(null)
  const [error, setError] = useState(false)
  const [lastQuestion, setLastQuestion] = useState('')
  const [step, setStep] = useState<Step | null>(null)

  useEffect(() => {
    hasSession().then(setSignedIn, () => setSignedIn(false))
  }, [])

  async function handleSignOut() {
    await logout()
    setAnswer(null)
    setError(false)
    setSignedIn(false)
  }

  async function handleSubmit(question: string) {
    setLastQuestion(question)
    setIsLoading(true)
    setAnswer(null)
    setSelectedCitation(null)
    setError(false)
    setStep(null)
    try {
      const result = await ask(question, setStep)
      setAnswer(result)
    } catch (err) {
      if (err instanceof SignedOutError) setSignedIn(false)
      else setError(true)
    } finally {
      setIsLoading(false)
    }
  }

  if (signedIn === null) return null
  if (!signedIn) return <Login onSignedIn={() => setSignedIn(true)} />

  return (
    <div className="app-shell">
      <Header onSignOut={() => void handleSignOut()} />
      <main className="main-content">
        <div className="question-row">
          <QuestionForm onSubmit={handleSubmit} isLoading={isLoading} step={step} />
        </div>
        {error && (
          <div className="error-callout" role="alert">
            <span>Could not reach the guideline service. Try again.</span>
            <button className="retry-button" type="button" onClick={() => void handleSubmit(lastQuestion)}>
              Retry
            </button>
          </div>
        )}
        {(answer || isLoading) && (
          <div className="results-layout">
            <AnswerCard answer={answer} isLoading={isLoading} step={step} onCitationSelect={setSelectedCitation} />
            {answer?.found && (
              <SourcesPanel
                citations={answer.citations}
                selectedCitation={selectedCitation}
                onSelect={setSelectedCitation}
              />
            )}
          </div>
        )}
      </main>
      <footer className="site-footer">
        Proof of concept. Answers are grounded in EAST guidelines and are not a substitute for clinical judgment.
      </footer>
    </div>
  )
}
