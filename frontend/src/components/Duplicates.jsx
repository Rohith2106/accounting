import React, { useState } from 'react'

const API_URL = '/api'

export default function Duplicates() {
  const [loading, setLoading] = useState(false)
  const [duplicates, setDuplicates] = useState([])
  const [error, setError] = useState(null)
  const [thresholds, setThresholds] = useState({
    sim_threshold: 0.85,
    amount_tolerance: 0.01,
    max_days_apart: 7,
  })

  const handleScan = async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await fetch(`${API_URL}/duplicates/scan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(thresholds),
      })

      if (!response.ok) throw new Error('Duplicate scan failed')
      const data = await response.json()
      setDuplicates(data.duplicates || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this entry?')) return

    try {
      const response = await fetch(`${API_URL}/ledger/${id}`, {
        method: 'DELETE',
      })
      if (!response.ok) throw new Error('Failed to delete entry')
      handleScan() // Refresh list
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="card">
      <h2>Find Duplicate Entries</h2>

      <div className="grid">
        <div className="form-group">
          <label>Similarity Threshold (0.7 - 1.0):</label>
          <input
            type="number"
            min="0.7"
            max="1.0"
            step="0.01"
            value={thresholds.sim_threshold}
            onChange={(e) => setThresholds({ ...thresholds, sim_threshold: parseFloat(e.target.value) })}
          />
        </div>

        <div className="form-group">
          <label>Amount Tolerance ($):</label>
          <input
            type="number"
            min="0"
            max="1"
            step="0.01"
            value={thresholds.amount_tolerance}
            onChange={(e) => setThresholds({ ...thresholds, amount_tolerance: parseFloat(e.target.value) })}
          />
        </div>

        <div className="form-group">
          <label>Max Days Apart:</label>
          <input
            type="number"
            min="0"
            max="30"
            value={thresholds.max_days_apart}
            onChange={(e) => setThresholds({ ...thresholds, max_days_apart: parseInt(e.target.value) })}
          />
        </div>
      </div>

      <button className="button" onClick={handleScan} disabled={loading}>
        {loading ? 'Scanning...' : 'Scan for Duplicates'}
      </button>

      {error && <div className="error">{error}</div>}

      {duplicates.length > 0 && (
        <div style={{ marginTop: '1rem' }}>
          <div className="success">Found {duplicates.length} potential duplicate pair(s)</div>
          {duplicates.map((dup, idx) => (
            <div key={idx} className="card" style={{ marginTop: '1rem' }}>
              <h3>Duplicate Pair #{idx + 1} - Similarity: {(dup.score * 100).toFixed(1)}% ({dup.reason})</h3>
              <div className="grid">
                <div className="entry-item">
                  <h4>Entry 1 (ID: {dup.left_id})</h4>
                  <p>Date: {dup.left_entry.date || 'N/A'}</p>
                  <p>Vendor: {dup.left_entry.vendor || 'N/A'}</p>
                  <p>Amount: ${dup.left_entry.amount?.toFixed(2) || '0.00'}</p>
                  <p>Narration: {dup.left_entry.narration || 'N/A'}</p>
                  <button
                    className="button button-danger"
                    onClick={() => handleDelete(dup.left_id)}
                    style={{ marginTop: '0.5rem' }}
                  >
                    Delete Entry {dup.left_id}
                  </button>
                </div>

                <div className="entry-item">
                  <h4>Entry 2 (ID: {dup.right_id})</h4>
                  <p>Date: {dup.right_entry.date || 'N/A'}</p>
                  <p>Vendor: {dup.right_entry.vendor || 'N/A'}</p>
                  <p>Amount: ${dup.right_entry.amount?.toFixed(2) || '0.00'}</p>
                  <p>Narration: {dup.right_entry.narration || 'N/A'}</p>
                  <button
                    className="button button-danger"
                    onClick={() => handleDelete(dup.right_id)}
                    style={{ marginTop: '0.5rem' }}
                  >
                    Delete Entry {dup.right_id}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && duplicates.length === 0 && duplicates.length !== undefined && (
        <div className="warning" style={{ marginTop: '1rem' }}>
          No duplicates found. Try lowering the similarity threshold.
        </div>
      )}
    </div>
  )
}

