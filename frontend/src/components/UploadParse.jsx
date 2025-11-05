import React, { useState } from 'react'

const API_URL = '/api'

export default function UploadParse() {
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)
  const [saveResult, setSaveResult] = useState(null)

  const handleFileChange = (e) => {
    setFile(e.target.files[0])
    setResult(null)
    setError(null)
    setSaveResult(null)
  }

  const handleUpload = async () => {
    if (!file) return

    setLoading(true)
    setError(null)
    setSaveResult(null)
    
    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch(`${API_URL}/parse`, {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        throw new Error('Failed to parse file')
      }

      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleSave = async () => {
    if (!result) return

    setSaving(true)
    setError(null)
    setSaveResult(null)

    try {
      const response = await fetch(`${API_URL}/ledger/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          vendor: result.vendor,
          date: result.date,
          amount: result.amount,
          raw_text: result.raw_text,
        }),
      })

      if (!response.ok) throw new Error('Failed to save entry')
      const data = await response.json()

      if (data.duplicate || data.is_duplicate) {
        setSaveResult({
          type: 'warning',
          message: `Potential duplicate detected! Similarity: ${((data.duplicate_score || 0) * 100).toFixed(1)}%`,
          existing: data.existing_entry,
        })
      } else {
        setSaveResult({ type: 'success', message: 'Entry saved successfully!' })
        setResult(null)
        setFile(null)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="card">
      <h2>Upload Invoice/Receipt/PDF</h2>
      
      <div className="file-upload" onClick={() => document.getElementById('file-input').click()}>
        <input
          id="file-input"
          type="file"
          accept=".png,.jpg,.jpeg,.pdf"
          onChange={handleFileChange}
        />
        <p>{file ? file.name : 'Click to upload file (PNG, JPG, PDF)'}</p>
      </div>

      {file && (
        <button className="button" onClick={handleUpload} disabled={loading}>
          {loading ? 'Parsing...' : 'Parse File'}
        </button>
      )}

      {error && <div className="error">{error}</div>}

      {saveResult && (
        <div className={saveResult.type === 'success' ? 'success' : 'warning'} style={{ marginTop: '1rem' }}>
          {saveResult.message}
          {saveResult.existing && (
            <div style={{ marginTop: '0.5rem' }}>
              <p>Existing Entry: ID {saveResult.existing.id}, Date: {saveResult.existing.date}, Amount: ${saveResult.existing.amount}</p>
            </div>
          )}
        </div>
      )}

      {result && (
        <div className="card" style={{ marginTop: '1rem' }}>
          <h3>Parsed Results</h3>
          <div className="form-group">
            <label>Vendor:</label>
            <input type="text" value={result.vendor || ''} readOnly />
          </div>
          <div className="form-group">
            <label>Amount:</label>
            <input type="number" value={result.amount || ''} readOnly />
          </div>
          <div className="form-group">
            <label>Date:</label>
            <input type="text" value={result.date || ''} readOnly />
          </div>
          <div className="form-group">
            <label>Raw Text:</label>
            <textarea value={result.raw_text?.substring(0, 500) || ''} readOnly />
          </div>
          <button className="button" onClick={handleSave} disabled={saving}>
            {saving ? 'Saving...' : 'Save to Ledger'}
          </button>
        </div>
      )}
    </div>
  )
}

