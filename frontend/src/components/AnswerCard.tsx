import type { Answer } from '../types'

type AnswerCardProps = {
  answer: Answer | null
  isLoading: boolean
  onCitationSelect: (n: number) => void
}

function renderCitations(text: string, answer: Answer, onSelect: (n: number) => void) {
  return text.split(/(\[\d+\])/g).map((part, index) => {
    const marker = /^\[(\d+)\]$/.exec(part)
    if (!marker) return part
    const n = Number(marker[1])
    if (!answer.citations.some((citation) => citation.n === n)) return part
    return (
      <button
        className="citation-button"
        key={`${n}-${index}`}
        type="button"
        aria-label={`View source ${n}`}
        onClick={() => onSelect(n)}
      >
        {n}
      </button>
    )
  })
}

export function AnswerCard({ answer, isLoading, onCitationSelect }: AnswerCardProps) {
  if (!answer && !isLoading) return null

  return (
    <section className="answer-card" aria-labelledby="answer-heading" aria-busy={isLoading}>
      <div className="card-heading-row">
        <div>
          <div className="section-eyebrow">Guideline answer</div>
          <h2 id="answer-heading">Answer</h2>
        </div>
        {answer?.found && <span className="grounded-badge">EAST sources</span>}
      </div>
      {isLoading ? (
        <div className="skeleton" role="status" aria-label="Searching guidelines">
          <span />
          <span />
          <span />
          <span />
          <span />
        </div>
      ) : answer?.found ? (
        <div className="answer-content">
          {answer.answer.split(/\n\n+/).map((block, index) => {
            const heading = /^### (.+)\n([\s\S]*)$/.exec(block)
            return heading ? (
              <section className="answer-section" key={index}>
                <h3>{heading[1]}</h3>
                <p>{renderCitations(heading[2], answer, onCitationSelect)}</p>
              </section>
            ) : (
              <p key={index}>{renderCitations(block, answer, onCitationSelect)}</p>
            )
          })}
        </div>
      ) : (
        <div className="not-found" role="status">
          <div className="not-found-icon" aria-hidden="true">i</div>
          <div>
            <h3>No applicable recommendation found</h3>
            <p>No applicable recommendation was found in the EAST guidelines.</p>
          </div>
        </div>
      )}
    </section>
  )
}
