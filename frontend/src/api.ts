import { foundAnswer, notFoundAnswer } from './mocks'
import type { Answer } from './types'

export async function ask(question: string): Promise<Answer> {
  // Mock answers are available only when explicitly enabled for a local demo.
  if (import.meta.env.VITE_USE_MOCK === 'true') {
    await new Promise((resolve) => window.setTimeout(resolve, 900))
    const isUncovered = /pediatric[\s-]+burn|burn[\s-]+injur/i.test(question)
    const mock = isUncovered ? notFoundAnswer : foundAnswer
    return { ...mock, question, citations: [...mock.citations] }
  }

  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (!response.ok) throw new Error(`Guideline request failed with status ${response.status}`)
  return response.json() as Promise<Answer>
}
