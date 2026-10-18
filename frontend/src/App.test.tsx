import { afterEach, expect, it } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import App from './App'

afterEach(cleanup)

it('shows the hero heading', () => {
  render(<App />)
  expect(screen.getByRole('heading', { name: 'Ask a trauma care question.' })).toBeTruthy()
})
