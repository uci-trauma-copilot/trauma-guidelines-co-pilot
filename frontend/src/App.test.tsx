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
  return user
}

describe('guideline search', () => {
  it('shows an answer with numbered citations after submission', async () => {
    await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByRole('heading', { name: 'Blunt Hepatic Injury' }, { timeout: 2500 })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Blunt Splenic Injury' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'View source 1' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'View source 2' })).toBeTruthy()
    expect(screen.getByText('Page 4')).toBeTruthy()
    expect(screen.getByText('Page 5')).toBeTruthy()
  })

  it('highlights the source selected from citation 2', async () => {
    const user = await submitQuestion('What is the protocol for VTE prophylaxis?')
    const citation = await screen.findByRole('button', { name: 'View source 2' }, { timeout: 2500 })
    await user.click(citation)

    const source = screen.getByRole('button', {
      name: /Splenic Injury, Blunt, Selective Nonoperative Management of 2012/,
    })
    expect(source.getAttribute('aria-pressed')).toBe('true')
    expect(source.classList.contains('selected')).toBe(true)
  })

  it('shows a no-recommendation callout without sources for an uncovered topic', async () => {
    await submitQuestion('What do the guidelines say about pediatric burn care?')

    expect(await screen.findByRole('heading', { name: 'No applicable recommendation found' }, { timeout: 2500 })).toBeTruthy()
    expect(screen.getByText('No applicable recommendation was found in the EAST guidelines.')).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Sources' })).toBeNull()
    expect(screen.queryByRole('button', { name: /View source/ })).toBeNull()
  })
})
