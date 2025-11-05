import React, { useState } from 'react'

const API_URL = '/api'

export default function Reconcile() {
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleFileChange = (e) => {
    setFile(e.target.files[0])
    setResult(null)
    setError(null)
  }

  const handleReconcile = async () => {
    if (!file) return

    setLoading(true)
    setError(null)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(`${API_URL}/reconcile/upload`, {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) throw new Error('Reconciliation failed')
      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h2>Bank Reconciliation</h2>
      <p>Upload a CSV file with columns: date, vendor, amount, memo</p>

      <div className="file-upload" onClick={() => document.getElementById('csv-input').click()}>
        <input
          id="csv-input"
          type="file"
          accept=".csv"
          onChange={handleFileChange}
        />
        <p>{file ? file.name : 'Click to upload CSV file'}</p>
      </div>

      {file && (
        <button className="button" onClick={handleReconcile} disabled={loading}>
          {loading ? 'Reconciling...' : 'Run Reconciliation'}
        </button>
      )}

      {error && <div className="error">{error}</div>}

      {result && (
        <div style={{ marginTop: '1rem' }}>
          <div className="card">
            <h3>Matched ({result.matched?.length || 0})</h3>
            {result.matched?.length > 0 ? (
              <table className="table">
                <thead>
                  <tr>
                    <th>Ledger</th>
                    <th>Bank</th>
                  </tr>
                </thead>
                <tbody>
                  {result.matched.slice(0, 20).map((match, idx) => (
                    <tr key={idx}>
                      <td>{JSON.stringify(match.ledger)}</td>
                      <td>{JSON.stringify(match.bank)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p>No matches found.</p>
            )}
          </div>

          <div className="card">
            <h3>Unmatched Ledger ({result.unmatched_ledger?.length || 0})</h3>
            {result.unmatched_ledger?.length > 0 ? (
              <table className="table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Vendor</th>
                    <th>Amount</th>
                    <th>Memo</th>
                  </tr>
                </thead>
                <tbody>
                  {result.unmatched_ledger.slice(0, 20).map((txn, idx) => (
                    <tr key={idx}>
                      <td>{txn.date || 'N/A'}</td>
                      <td>{txn.vendor || 'N/A'}</td>
                      <td>${txn.amount?.toFixed(2) || '0.00'}</td>
                      <td>{txn.memo || 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p>All ledger entries matched.</p>
            )}
          </div>

          <div className="card">
            <h3>Unmatched Bank ({result.unmatched_bank?.length || 0})</h3>
            {result.unmatched_bank?.length > 0 ? (
              <table className="table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Vendor</th>
                    <th>Amount</th>
                    <th>Memo</th>
                  </tr>
                </thead>
                <tbody>
                  {result.unmatched_bank.slice(0, 20).map((txn, idx) => (
                    <tr key={idx}>
                      <td>{txn.date || 'N/A'}</td>
                      <td>{txn.vendor || 'N/A'}</td>
                      <td>${txn.amount?.toFixed(2) || '0.00'}</td>
                      <td>{txn.memo || 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p>All bank transactions matched.</p>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

