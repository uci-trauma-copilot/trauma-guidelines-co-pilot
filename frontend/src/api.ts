import { foundAnswer, notFoundAnswer } from './mocks'
import type { Answer } from './types'

export async function ask(question: string): Promise<Answer> {
  // SCRUM-14 swaps this mock for a fetch to /api/ask.
  await new Promise((resolve) => window.setTimeout(resolve, 900))
  const isUncovered = /pediatric[\s-]+burn|burn[\s-]+injur/i.test(question)
  const mock = isUncovered ? notFoundAnswer : foundAnswer
  return { ...mock, question, citations: [...mock.citations] }
}
