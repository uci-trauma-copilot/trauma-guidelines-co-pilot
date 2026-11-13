export type Citation = {
  n: number
  doc_title: string
  page_number: number
  pdf_url?: string | null
  image_url?: string | null
}

export type Step = 'searching' | 'writing' | 'verifying' | 'retrying'

export type Answer = {
  question: string
  found: boolean
  answer: string
  citations: Citation[]
}
