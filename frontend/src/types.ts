export type Citation = {
  n: number
  doc_title: string
  page_number: number
  image_url?: string
}

export type Step = 'searching' | 'writing' | 'verifying' | 'retrying'

export type Answer = {
  question: string
  found: boolean
  answer: string
  citations: Citation[]
}
