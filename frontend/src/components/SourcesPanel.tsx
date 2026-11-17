import { useEffect, useRef } from 'react'
import type { Citation } from '../types'

type SourcesPanelProps = {
  citations: Citation[]
  selectedCitation: number | null
  onSelect: (n: number) => void
}

export function SourcesPanel({ citations, selectedCitation, onSelect }: SourcesPanelProps) {
  const sourceRefs = useRef(new Map<number, HTMLElement>())

  useEffect(() => {
    if (selectedCitation !== null) {
      sourceRefs.current.get(selectedCitation)?.scrollIntoView?.({ behavior: 'smooth', block: 'nearest' })
    }
  }, [selectedCitation])

  if (citations.length === 0) return null

  return (
    <aside className="sources-panel" aria-labelledby="sources-heading">
      <div className="sources-heading-row">
        <div>
          <div className="section-eyebrow">Evidence</div>
          <h2 id="sources-heading">Sources</h2>
        </div>
        <span className="source-count">{citations.length} cited</span>
      </div>
      <div className="source-list">
        {citations.map((citation) => {
          const selected = selectedCitation === citation.n
          const setRef = (element: HTMLElement | null) => {
            if (element) sourceRefs.current.set(citation.n, element)
            else sourceRefs.current.delete(citation.n)
          }
          const className = `source-card${selected ? ' selected' : ''}`
          const content = (
            <>
              <span className="source-card-top">
                <span className="source-number">{citation.n}</span>
                <span className="source-type">EAST guideline</span>
              </span>
              <span className="source-title">{citation.doc_title}</span>
              <span className="source-page">Page {citation.page_number}</span>
              {citation.image_url && (
                <img
                  className="page-image"
                  src={citation.image_url}
                  alt={`Page ${citation.page_number} of ${citation.doc_title}`}
                  loading="lazy"
                  // Hide the picture rather than show a broken image icon.
                  onError={(event) => {
                    event.currentTarget.hidden = true
                  }}
                />
              )}
            </>
          )

          // A guideline we don't have as a PDF stays a plain card.
          if (!citation.pdf_url) {
            return (
              <button
                key={citation.n}
                ref={setRef}
                className={className}
                type="button"
                aria-pressed={selected}
                onClick={() => onSelect(citation.n)}
              >
                {content}
              </button>
            )
          }

          return (
            <a
              key={citation.n}
              ref={setRef}
              className={className}
              href={citation.pdf_url}
              target="_blank"
              rel="noreferrer"
              aria-current={selected ? 'true' : undefined}
              onClick={() => onSelect(citation.n)}
            >
              {content}
            </a>
          )
        })}
      </div>
    </aside>
  )
}
