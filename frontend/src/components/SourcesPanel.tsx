import { useEffect, useRef } from 'react'
import type { Citation } from '../types'

type SourcesPanelProps = {
  citations: Citation[]
  selectedCitation: number | null
  onSelect: (n: number) => void
}

export function SourcesPanel({ citations, selectedCitation, onSelect }: SourcesPanelProps) {
  const sourceRefs = useRef(new Map<number, HTMLButtonElement>())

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
        {citations.map((citation) => (
          <button
            key={citation.n}
            ref={(element) => {
              if (element) sourceRefs.current.set(citation.n, element)
              else sourceRefs.current.delete(citation.n)
            }}
            className={`source-card${selectedCitation === citation.n ? ' selected' : ''}`}
            type="button"
            aria-pressed={selectedCitation === citation.n}
            onClick={() => onSelect(citation.n)}
          >
            <span className="source-card-top">
              <span className="source-number">{citation.n}</span>
              <span className="source-type">EAST guideline</span>
            </span>
            <span className="source-title">{citation.doc_title}</span>
            <span className="source-page">Page {citation.page_number}</span>
            {citation.image_url ? (
              <img className="page-image" src={citation.image_url} alt={`Page ${citation.page_number} preview`} />
            ) : (
              <span className="page-placeholder" aria-label="Page preview unavailable">
                <span className="page-placeholder-sheet" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </span>
                Page preview
              </span>
            )}
          </button>
        ))}
      </div>
    </aside>
  )
}
