import React, { useState } from 'react'

const API_URL = '/api'

export default function ClassifyPost() {
  const [formData, setFormData] = useState({
    amount: '',
    vendor: '',
    date: '',
    notes: '',
    category: '',
  })
  const [loading, setLoading] = useState(false)
  const [journalEntry, setJournalEntry] = useState(null)
  const [error, setError] = useState(null)
  const [saveResult, setSaveResult] = useState(null)

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value })
  }

  const handleClassify = async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch(`${API_URL}/classify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          amount: formData.amount ? parseFloat(formData.amount) : null,
          vendor: formData.vendor || null,
          date: formData.date || null,
          notes: formData.notes || null,
        }),
      })

      if (!response.ok) throw new Error('Classification failed')
      const data = await response.json()
      setFormData({ ...formData, category: data.category })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handlePost = async () => {
    if (!formData.category) {
      setError('Please classify the transaction first')
      return
    }

    setLoading(true)
    setError(null)

    try {
      const response = await fetch(`${API_URL}/post`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          amount: formData.amount ? parseFloat(formData.amount) : null,
          vendor: formData.vendor || null,
          date: formData.date || null,
          category: formData.category,
          notes: formData.notes || null,
        }),
      })

      if (!response.ok) throw new Error('Posting failed')
      const data = await response.json()
      setJournalEntry(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async () => {
    if (!formData.category || !journalEntry) {
      setError('Please classify and post the transaction first')
      return
    }

    setLoading(true)
    setError(null)
    setSaveResult(null)

    try {
      const response = await fetch(`${API_URL}/ledger/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          amount: formData.amount ? parseFloat(formData.amount) : null,
          vendor: formData.vendor || null,
          date: formData.date || null,
          category: formData.category,
          notes: formData.notes || null,
        }),
      })

      if (!response.ok) throw new Error('Save failed')
      const data = await response.json()

      if (data.duplicate || data.is_duplicate) {
        setSaveResult({
          type: 'warning',
          message: `Potential duplicate detected! Similarity: ${((data.duplicate_score || 0) * 100).toFixed(1)}%`,
          existing: data.existing_entry || data.duplicate_info?.existing_entry,
        })
      } else {
        setSaveResult({ type: 'success', message: 'Entry saved successfully!' })
        // Reset form
        setFormData({ amount: '', vendor: '', date: '', notes: '', category: '' })
        setJournalEntry(null)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h2>Classify & Post Transaction</h2>

      <div className="form-group">
        <label>Vendor:</label>
        <input
          type="text"
          name="vendor"
          value={formData.vendor}
          onChange={handleChange}
          placeholder="Enter vendor name"
        />
      </div>

      <div className="form-group">
        <label>Amount:</label>
        <input
          type="number"
          name="amount"
          value={formData.amount}
          onChange={handleChange}
          placeholder="Enter amount"
          step="0.01"
        />
      </div>

      <div className="form-group">
        <label>Date:</label>
        <input
          type="date"
          name="date"
          value={formData.date}
          onChange={handleChange}
        />
      </div>

      <div className="form-group">
        <label>Notes:</label>
        <textarea
          name="notes"
          value={formData.notes}
          onChange={handleChange}
          placeholder="Enter transaction notes"
        />
      </div>

      <div className="form-group">
        <label>Category:</label>
        <input
          type="text"
          name="category"
          value={formData.category}
          readOnly
          placeholder="Classify to get category"
        />
      </div>

      <div style={{ display: 'flex', gap: '1rem', marginTop: '1rem' }}>
        <button className="button" onClick={handleClassify} disabled={loading}>
          Classify
        </button>
        <button
          className="button button-secondary"
          onClick={handlePost}
          disabled={loading || !formData.category}
        >
          Post
        </button>
        <button
          className="button"
          onClick={handleSave}
          disabled={loading || !journalEntry}
        >
          Save to Ledger
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {saveResult && (
        <div className={saveResult.type === 'success' ? 'success' : 'warning'}>
          {saveResult.message}
          {saveResult.existing && (
            <div style={{ marginTop: '0.5rem' }}>
              <p>Existing Entry: ID {saveResult.existing.id}, Date: {saveResult.existing.date}, Amount: ${saveResult.existing.amount}</p>
            </div>
          )}
        </div>
      )}

      {journalEntry && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>Journal Entry</h3>
          <p><strong>Narration:</strong> {journalEntry.narration}</p>
          <table className="table">
            <thead>
              <tr>
                <th>Account</th>
                <th>Debit</th>
                <th>Credit</th>
              </tr>
            </thead>
            <tbody>
              {journalEntry.lines.map((line, idx) => (
                <tr key={idx}>
                  <td>{line.account}</td>
                  <td>{line.debit > 0 ? line.debit.toFixed(2) : '-'}</td>
                  <td>{line.credit > 0 ? line.credit.toFixed(2) : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

