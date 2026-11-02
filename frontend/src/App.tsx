import { useState } from 'react'
import { ask } from './api'
import { AnswerCard } from './components/AnswerCard'
import { Header } from './components/Header'
import { QuestionForm } from './components/QuestionForm'
import { SourcesPanel } from './components/SourcesPanel'
import type { Answer, Step } from './types'

const peterFiles = import.meta.glob<string>('./assets/peter-lab-coat.png', {
  eager: true,
  query: '?url',
  import: 'default',
})
const peterUrl = Object.values(peterFiles)[0]

export default function App() {
  const [answer, setAnswer] = useState<Answer | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [selectedCitation, setSelectedCitation] = useState<number | null>(null)
  const [error, setError] = useState(false)
  const [lastQuestion, setLastQuestion] = useState('')
  const [step, setStep] = useState<Step | null>(null)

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
    } catch {
      setError(true)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <Header />
      <main className="main-content">
        <div className="question-row">
          <QuestionForm onSubmit={handleSubmit} isLoading={isLoading} step={step} />
          {/* Add src/assets/peter-lab-coat.png to show Peter here. */}
          {peterUrl && (
            <img className="peter" src={peterUrl} alt="" aria-hidden="true" />
          )}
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
