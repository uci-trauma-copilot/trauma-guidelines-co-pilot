import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'

afterEach(cleanup)

async function submitQuestion(question: string) {
  const user = userEvent.setup()
  render(<App />)
  await user.type(screen.getByRole('textbox', { name: 'Your question' }), question)
  await user.click(screen.getByRole('button', { name: /Ask question/ }))
}

describe('guideline search', () => {
  it('shows an answer with numbered citations after submission', async () => {
    await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByRole('heading', { name: 'Blunt Hepatic Injury' }, { timeout: 2500 })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Blunt Splenic Injury' })).toBeTruthy()
    expect(screen.getByText(/\[1\]/)).toBeTruthy()
    expect(screen.getByText(/\[2\]/)).toBeTruthy()
  })

  it('shows a no-recommendation callout without sources for an uncovered topic', async () => {
    await submitQuestion('What do the guidelines say about pediatric burn care?')

    expect(await screen.findByRole('heading', { name: 'No applicable recommendation found' }, { timeout: 2500 })).toBeTruthy()
    expect(screen.getByText('No applicable recommendation was found in the EAST guidelines.')).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Sources' })).toBeNull()
    expect(screen.queryByRole('button', { name: /View source/ })).toBeNull()
  })
})
