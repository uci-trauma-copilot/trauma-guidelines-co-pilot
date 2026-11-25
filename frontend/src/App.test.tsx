import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'
import { AnswerCard } from './components/AnswerCard'
import { SourcesPanel } from './components/SourcesPanel'
import { foundAnswer, notFoundAnswer } from './mocks'

const fetchMock = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
  const { question } = JSON.parse(String(init?.body)) as { question: string }
  const answer = /pediatric burn/i.test(question) ? notFoundAnswer : foundAnswer
  return new Response(JSON.stringify({ ...answer, question }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
})

// The auth calls are answered here, so fetchMock only ever sees the ask calls.
let hasSession = true
const authCalls: string[] = []

function routedFetch(input: RequestInfo | URL, init?: RequestInit) {
  const url = String(input)
  if (url === '/api/session') return Promise.resolve(Response.json({ authenticated: hasSession }))
  if (url === '/api/login') {
    authCalls.push(url)
    const { passcode } = JSON.parse(String(init?.body)) as { passcode: string }
    if (passcode === 'right-passcode') hasSession = true
    return Promise.resolve(new Response(null, { status: hasSession ? 204 : 401 }))
  }
  if (url === '/api/logout') {
    authCalls.push(url)
    hasSession = false
    return Promise.resolve(new Response(null, { status: 204 }))
  }
  return fetchMock(input, init)
}

beforeEach(() => {
  fetchMock.mockClear()
  hasSession = true
  authCalls.length = 0
  vi.stubGlobal('fetch', vi.fn(routedFetch))
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

async function submitQuestion(question: string) {
  const user = userEvent.setup()
  render(<App />)
  await user.type(await screen.findByRole('textbox', { name: 'Your question' }), question)
  await user.click(screen.getByRole('button', { name: /Ask question/ }))
  return user
}

describe('guideline search', () => {
  it('renders markdown lists, bold text, and a clickable citation', async () => {
    const onCitationSelect = vi.fn()
    const answer = {
      ...foundAnswer,
      answer: '# Screening\n\nBased on the EAST guidelines:\n\n*   **Recommended Screening Tests [1]:** Obtain an ECG.\n- Follow up.\n\n1. Review the result.',
    }
    render(<AnswerCard answer={answer} isLoading={false} onCitationSelect={onCitationSelect} />)

    expect(screen.getByRole('heading', { name: 'Screening' })).toBeTruthy()
    const bullets = screen.getAllByRole('list')[0]
    expect(within(bullets).getAllByRole('listitem')).toHaveLength(2)
    const boldText = within(bullets).getByText(/Recommended Screening Tests/)
    expect(boldText.tagName).toBe('STRONG')
    const citation = within(boldText).getByRole('button', { name: 'View source 1' })
    await userEvent.setup().click(citation)
    expect(onCitationSelect).toHaveBeenCalledWith(1)
    expect(screen.getAllByRole('listitem')).toHaveLength(3)
  })

  it('keeps a bold line as a paragraph and renders a fully bold bullet', () => {
    const answer = {
      ...foundAnswer,
      answer: '**For Blunt Hepatic Injury:**\n\n*   **Heading:**',
    }
    render(<AnswerCard answer={answer} isLoading={false} onCitationSelect={vi.fn()} />)

    const boldLine = screen.getByText('For Blunt Hepatic Injury:')
    expect(boldLine.tagName).toBe('STRONG')
    expect(boldLine.parentElement?.tagName).toBe('P')
    const bullet = screen.getByRole('listitem')
    expect(within(bullet).getByText('Heading:').tagName).toBe('STRONG')
    expect(screen.getAllByRole('listitem')).toHaveLength(1)
  })

  it('renders each citation in grouped and adjacent markers as a button', async () => {
    const onCitationSelect = vi.fn()
    const answer = {
      ...foundAnswer,
      answer: 'Grouped [2, 4], compact [1,3], adjacent [2][4].',
      citations: [
        ...foundAnswer.citations,
        { n: 3, doc_title: 'Third source', page_number: 6 },
        { n: 4, doc_title: 'Fourth source', page_number: 7 },
      ],
    }
    render(<AnswerCard answer={answer} isLoading={false} onCitationSelect={onCitationSelect} />)

    expect(screen.getAllByRole('button', { name: 'View source 1' })).toHaveLength(1)
    expect(screen.getAllByRole('button', { name: 'View source 2' })).toHaveLength(2)
    expect(screen.getAllByRole('button', { name: 'View source 3' })).toHaveLength(1)
    expect(screen.getAllByRole('button', { name: 'View source 4' })).toHaveLength(2)
    await userEvent.setup().click(screen.getAllByRole('button', { name: 'View source 4' })[0])
    expect(onCitationSelect).toHaveBeenCalledWith(4)
  })

  it('shows an answer with numbered citations after submission', async () => {
    await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByRole('heading', { name: 'Blunt Hepatic Injury' }, { timeout: 2500 })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Blunt Splenic Injury' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'View source 1' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'View source 2' })).toBeTruthy()
    expect(screen.getByText('Page 4')).toBeTruthy()
    expect(screen.getByText('Page 5')).toBeTruthy()
    expect(fetchMock).toHaveBeenCalledWith('/api/ask/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: 'What is the protocol for VTE prophylaxis?' }),
    })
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

  it('shows an error for a failed request and retries the same question', async () => {
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({ detail: 'Pipeline failed' }), {
      status: 502,
      headers: { 'Content-Type': 'application/json' },
    }))
    const user = await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByRole('alert')).toHaveProperty(
      'textContent',
      'Could not reach the guideline service. Try again.Retry',
    )
    expect(screen.queryByRole('heading', { name: 'Blunt Hepatic Injury' })).toBeNull()

    await user.click(screen.getByRole('button', { name: 'Retry' }))
    expect(await screen.findByRole('heading', { name: 'Blunt Hepatic Injury' })).toBeTruthy()
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(fetchMock.mock.calls[1][1]?.body).toBe(JSON.stringify({
      question: 'What is the protocol for VTE prophylaxis?',
    }))
  })

  it('shows each pipeline step while the answer is on its way', async () => {
    let finish = () => {}
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        const encoder = new TextEncoder()
        controller.enqueue(encoder.encode('{"step": "searching"}\n{"step": "verifying"}\n'))
        finish = () => {
          controller.enqueue(encoder.encode(`${JSON.stringify(foundAnswer)}\n`))
          controller.close()
        }
      },
    })
    fetchMock.mockResolvedValueOnce(new Response(body, { status: 200 }))
    await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByText('Verifying answer…')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Verifying\.\.\./ })).toBeTruthy()
    finish()
    expect(await screen.findByRole('heading', { name: 'Blunt Hepatic Injury' })).toBeTruthy()
    expect(screen.queryByText('Verifying answer…')).toBeNull()
    expect(screen.getByRole('button', { name: /Ask question/ })).toBeTruthy()
  })

  it('shows when a model call is being retried', async () => {
    let finish = () => {}
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        const encoder = new TextEncoder()
        controller.enqueue(encoder.encode('{"step": "writing"}\n{"step": "retrying"}\n'))
        finish = () => {
          controller.enqueue(encoder.encode(`${JSON.stringify(foundAnswer)}\n`))
          controller.close()
        }
      },
    })
    fetchMock.mockResolvedValueOnce(new Response(body, { status: 200 }))
    await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByText('Taking longer than usual, retrying…')).toBeTruthy()
    expect(screen.getByRole('button', { name: /Retrying\.\.\./ })).toBeTruthy()
    finish()
    expect(await screen.findByRole('heading', { name: 'Blunt Hepatic Injury' })).toBeTruthy()
  })

  it('opens the cited PDF page in a new tab from a source card', () => {
    render(
      <SourcesPanel
        citations={[
          {
            n: 1,
            doc_title: 'Has a PDF',
            page_number: 12,
            pdf_url: '/api/guideline-pdfs/Has%20a%20PDF.pdf#page=12',
            image_url: '/api/guideline-pages/Has%20a%20PDF.pdf/12',
          },
          { n: 2, doc_title: 'No PDF', page_number: 3, pdf_url: null, image_url: null },
        ]}
        selectedCitation={null}
        onSelect={() => {}}
      />,
    )

    const link = screen.getByRole('link', { name: /Has a PDF/ })
    expect(link.getAttribute('href')).toBe('/api/guideline-pdfs/Has%20a%20PDF.pdf#page=12')
    expect(link.getAttribute('target')).toBe('_blank')
    expect(screen.getByRole('button', { name: /No PDF/ })).toBeTruthy()
  })

  it('shows the cited page image on a source card', () => {
    render(
      <SourcesPanel
        citations={[
          { n: 1, doc_title: 'Has a PDF', page_number: 12, image_url: '/api/guideline-pages/Has%20a%20PDF.pdf/12' },
          { n: 2, doc_title: 'No PDF', page_number: 3, image_url: null },
        ]}
        selectedCitation={null}
        onSelect={() => {}}
      />,
    )

    const images = screen.getAllByRole('img')
    expect(images).toHaveLength(1)
    expect(images[0].getAttribute('src')).toBe('/api/guideline-pages/Has%20a%20PDF.pdf/12')
    expect(images[0].getAttribute('alt')).toBe('Page 12 of Has a PDF')
  })

  it('shows the error callout when the stream reports a failure', async () => {
    fetchMock.mockResolvedValueOnce(new Response('{"step": "searching"}\n{"error": "Unable to answer the question."}\n', {
      status: 200,
    }))
    await submitQuestion('What is the protocol for VTE prophylaxis?')

    expect(await screen.findByRole('alert')).toBeTruthy()
  })
})

describe('passcode login', () => {
  it('shows the login screen when there is no session', async () => {
    hasSession = false
    render(<App />)

    expect(await screen.findByRole('heading', { name: 'Trauma Guidelines Co-Pilot' })).toBeTruthy()
    expect(screen.getByAltText('UCI Health')).toBeTruthy()
    expect(screen.queryByRole('textbox', { name: 'Your question' })).toBeNull()
  })

  it('rejects a wrong passcode and lets the right one in', async () => {
    hasSession = false
    const user = userEvent.setup()
    render(<App />)

    await user.type(await screen.findByLabelText('Passcode'), 'wrong')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByText('Incorrect passcode.')).toBeTruthy()

    await user.type(screen.getByLabelText('Passcode'), 'right-passcode')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByRole('textbox', { name: 'Your question' })).toBeTruthy()
  })

  it('returns to the login screen when the session has expired', async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 401 }))
    await submitQuestion('What is recommended?')

    expect(await screen.findByLabelText('Passcode')).toBeTruthy()
  })

  it('signs out from the header', async () => {
    const user = userEvent.setup()
    render(<App />)

    await user.click(await screen.findByRole('button', { name: 'Sign out' }))

    expect(await screen.findByLabelText('Passcode')).toBeTruthy()
    expect(authCalls).toEqual(['/api/logout'])
  })
})
