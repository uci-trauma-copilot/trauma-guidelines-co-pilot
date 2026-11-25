import { foundAnswer, notFoundAnswer } from './mocks'
import type { Answer, Step } from './types'

/** The session cookie is missing or expired, so the page should show the login screen. */
export class SignedOutError extends Error {}

export async function hasSession(): Promise<boolean> {
  if (import.meta.env.VITE_USE_MOCK === 'true') return true
  const response = await fetch('/api/session')
  if (!response.ok) return false
  const { authenticated } = (await response.json()) as { authenticated: boolean }
  return authenticated
}

/** Returns false for a wrong passcode. The server sets an httpOnly cookie on success. */
export async function login(passcode: string): Promise<boolean> {
  const response = await fetch('/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ passcode }),
  })
  if (response.status === 401) return false
  if (!response.ok) throw new Error(`Login failed with status ${response.status}`)
  return true
}

export async function logout(): Promise<void> {
  await fetch('/api/logout', { method: 'POST' })
}

export async function ask(question: string, onStep: (step: Step) => void = () => {}): Promise<Answer> {
  // Mock answers are available only when explicitly enabled for a local demo.
  if (import.meta.env.VITE_USE_MOCK === 'true') {
    for (const step of ['searching', 'writing', 'verifying'] as const) {
      onStep(step)
      await new Promise((resolve) => window.setTimeout(resolve, 300))
    }
    const isUncovered = /pediatric[\s-]+burn|burn[\s-]+injur/i.test(question)
    const mock = isUncovered ? notFoundAnswer : foundAnswer
    return { ...mock, question, citations: [...mock.citations] }
  }

  const response = await fetch('/api/ask/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (response.status === 401) throw new SignedOutError('Session expired')
  if (!response.ok || !response.body) throw new Error(`Guideline request failed with status ${response.status}`)

  // One JSON object per line: a {"step"} line as each stage starts, then the answer.
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (value) buffer += value
    const lines = done ? [buffer] : buffer.split('\n')
    buffer = done ? '' : (lines.pop() ?? '')
    for (const line of lines) {
      if (!line.trim()) continue
      const message = JSON.parse(line) as { step?: Step; error?: string } & Partial<Answer>
      if (message.error) throw new Error(message.error)
      if (message.step) onStep(message.step)
      else return message as Answer
    }
    if (done) throw new Error('Guideline stream ended without an answer')
  }
}
