import { useState, type FormEvent, type KeyboardEvent } from 'react'
import type { Step } from '../types'

const examples = [
  'Should older adults with a hip fracture get orthogeriatric care?',
  'Can penetrating colon injuries be repaired primarily?',
  'Should TEG or ROTEM guide transfusion in bleeding trauma patients?',
]

type QuestionFormProps = {
  onSubmit: (question: string) => void
  isLoading: boolean
  step?: Step | null
}

const BUTTON_LABELS: Record<Step, string> = {
  searching: 'Searching...',
  writing: 'Writing...',
  verifying: 'Verifying...',
  retrying: 'Retrying...',
}

export function QuestionForm({ onSubmit, isLoading, step = null }: QuestionFormProps) {
  const [question, setQuestion] = useState('')

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = question.trim()
    if (trimmed && !isLoading) onSubmit(trimmed)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  return (
    <section className="question-panel" aria-labelledby="question-heading">
      <div className="section-eyebrow">Guideline search</div>
      <h1 id="question-heading">Ask a trauma care question.</h1>
      <p className="question-intro">
        Review a focused answer with citations to the exact EAST guideline pages.
      </p>
      <form onSubmit={submit}>
        <label className="field-label" htmlFor="question-input">
          Your question
        </label>
        <div className="input-shell">
          <textarea
            id="question-input"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about a trauma practice management guideline..."
            rows={4}
          />
          <div className="input-actions">
            <span className="keyboard-hint">Enter to ask · Shift+Enter for a new line</span>
            <button className="submit-button" type="submit" disabled={!question.trim() || isLoading}>
              {isLoading ? BUTTON_LABELS[step ?? 'searching'] : 'Ask question'}
              <span aria-hidden="true">→</span>
            </button>
          </div>
        </div>
      </form>
      <div className="examples" aria-label="Example questions">
        <span className="examples-label">Try a question</span>
        <div className="example-list">
          {examples.map((example) => (
            <button
              className="example-chip"
              key={example}
              type="button"
              onClick={() => setQuestion(example)}
            >
              {example}
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
