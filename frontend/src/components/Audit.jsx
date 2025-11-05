import React, { useState } from 'react'

const API_URL = '/api'

export default function Audit() {
  const [loading, setLoading] = useState(false)
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState(null)

  const handleGenerate = async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch(`${API_URL}/audit`, {
        method: 'POST',
      })

      if (!response.ok) throw new Error('Audit generation failed')
      const data = await response.json()
      setSummary(data.summary)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h2>Audit Report</h2>
      <p>Generate a summary of all ledger entries and transactions.</p>

      <button className="button" onClick={handleGenerate} disabled={loading}>
        {loading ? 'Generating...' : 'Generate Audit Summary'}
      </button>

      {error && <div className="error">{error}</div>}

      {summary && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>Summary</h3>
          <div style={{ whiteSpace: 'pre-wrap' }}>{summary}</div>
        </div>
      )}
    </div>
  )
}

