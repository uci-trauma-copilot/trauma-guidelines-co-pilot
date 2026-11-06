import type { ReactNode } from 'react'
import type { Answer, Step } from '../types'

type AnswerCardProps = {
  answer: Answer | null
  isLoading: boolean
  step?: Step | null
  onCitationSelect: (n: number) => void
}

const STEP_LABELS: Record<Step, string> = {
  searching: 'Searching guidelines',
  writing: 'Writing answer',
  verifying: 'Verifying answer',
  retrying: 'Taking longer than usual, retrying',
}

function renderInline(text: string, answer: Answer, onSelect: (n: number) => void): ReactNode[] {
  return text.split(/(\*\*.*?\*\*|\[\d+(?:\s*,\s*\d+)*\])/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return <strong key={index}>{renderInline(part.slice(2, -2), answer, onSelect)}</strong>
    }
    const marker = /^\[(\d+(?:\s*,\s*\d+)*)\]$/.exec(part)
    if (!marker) return part
    return marker[1].split(/\s*,\s*/).map((value, citationIndex) => {
      const n = Number(value)
      if (!answer.citations.some((citation) => citation.n === n)) return `[${n}]`
      return (
        <button
          className="citation-button"
          key={`${n}-${index}-${citationIndex}`}
          type="button"
          aria-label={`View source ${n}`}
          onClick={() => onSelect(n)}
        >
          {n}
        </button>
      )
    })
  })
}

function renderMarkdown(text: string, answer: Answer, onSelect: (n: number) => void): ReactNode[] {
  const blocks: ReactNode[] = []
  const lines = text.replace(/\r\n?/g, '\n').split('\n')
  let paragraph: string[] = []
  let listItems: string[] = []
  let listType: 'ul' | 'ol' | null = null

  function flushParagraph() {
    if (paragraph.length === 0) return
    blocks.push(<p key={blocks.length}>{renderInline(paragraph.join('\n'), answer, onSelect)}</p>)
    paragraph = []
  }

  function flushList() {
    if (!listType) return
    const items = listItems.map((item, index) => (
      <li key={index}>{renderInline(item, answer, onSelect)}</li>
    ))
    blocks.push(listType === 'ul' ? <ul key={blocks.length}>{items}</ul> : <ol key={blocks.length}>{items}</ol>)
    listItems = []
    listType = null
  }

  for (const line of lines) {
    const heading = /^\s*#{1,6}\s+(.+)$/.exec(line)
    const bullet = /^\s*[*-]\s+(.*)$/.exec(line)
    const numbered = /^\s*\d+\.\s*(.*)$/.exec(line)

    if (!line.trim()) {
      flushParagraph()
      flushList()
    } else if (heading) {
      flushParagraph()
      flushList()
      blocks.push(<h3 key={blocks.length}>{renderInline(heading[1], answer, onSelect)}</h3>)
    } else if (bullet || numbered) {
      flushParagraph()
      const nextType = bullet ? 'ul' : 'ol'
      if (listType && listType !== nextType) flushList()
      listType = nextType
      listItems.push((bullet || numbered)![1])
    } else {
      flushList()
      paragraph.push(line)
    }
  }

  flushParagraph()
  flushList()
  return blocks
}

export function AnswerCard({ answer, isLoading, step = null, onCitationSelect }: AnswerCardProps) {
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
        <div role="status" aria-live="polite" aria-label={STEP_LABELS[step ?? 'searching']}>
          <p className="status-step">{STEP_LABELS[step ?? 'searching']}…</p>
          <div className="skeleton" aria-hidden="true">
            <span />
            <span />
            <span />
            <span />
            <span />
          </div>
        </div>
      ) : answer?.found ? (
        <div className="answer-content">
          {renderMarkdown(answer.answer, answer, onCitationSelect)}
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
