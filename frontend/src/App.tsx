import { Header } from './components/Header'

export default function App() {
  return (
    <div className="app-shell">
      <Header />
      <main className="main-content">
        <section className="hero" aria-labelledby="hero-heading">
          <div className="section-eyebrow">Guideline search</div>
          <h1 id="hero-heading">Ask a trauma care question.</h1>
          <p>Review a focused answer with citations to the exact EAST guideline pages.</p>
        </section>
      </main>
      <footer className="site-footer">
        Proof of concept. Answers are grounded in EAST guidelines and are not a substitute for clinical judgment.
      </footer>
    </div>
  )
}
