import React, { useState, useEffect } from 'react'

const API_URL = '/api'

export default function Ledger() {
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchEntries = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`${API_URL}/ledger`)
      if (!response.ok) throw new Error('Failed to fetch entries')
      const data = await response.json()
      setEntries(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchEntries()
  }, [])

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this entry?')) return

    try {
      const response = await fetch(`${API_URL}/ledger/${id}`, {
        method: 'DELETE',
      })
      if (!response.ok) throw new Error('Failed to delete entry')
      fetchEntries()
    } catch (err) {
      setError(err.message)
    }
  }

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A'
    try {
      const date = new Date(dateStr)
      return date.toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric' 
      })
    } catch {
      return dateStr
    }
  }

  const formatAmount = (amount) => {
    if (amount === null || amount === undefined) return '0.00'
    return parseFloat(amount).toFixed(2)
  }

  if (loading) return <div className="loading">Loading ledger entries...</div>
  if (error) return <div className="error">{error}</div>

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
        <h2>Receipt Ledger</h2>
        <button className="button" onClick={fetchEntries}>Refresh</button>
      </div>

      {entries.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '2rem', color: '#666' }}>
          <p>No receipt entries found.</p>
          <p style={{ fontSize: '0.9rem', marginTop: '0.5rem' }}>
            Upload receipts using the "Upload & Parse" tab to add entries.
          </p>
        </div>
      ) : (
        <>
          <div style={{ marginBottom: '1rem', color: '#666' }}>
            Total entries: <strong>{entries.length}</strong>
          </div>
          <div className="entry-list">
            {entries.map((entry) => (
              <div key={entry.id} className="entry-item">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', gap: '1rem' }}>
                  <div style={{ flex: 1 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', marginBottom: '0.5rem' }}>
                      <h3 style={{ margin: 0, color: '#333' }}>
                        {entry.vendor || 'Unknown Vendor'}
                      </h3>
                      <span style={{ 
                        fontSize: '1.2rem', 
                        fontWeight: 'bold', 
                        color: '#007bff' 
                      }}>
                        ${formatAmount(entry.amount)}
                      </span>
                    </div>
                    
                    <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '0.5rem 1rem', fontSize: '0.9rem', color: '#666' }}>
                      <strong>Date:</strong>
                      <span>{formatDate(entry.date)}</span>
                      
                      {entry.raw_text && (
                        <>
                          <strong>OCR Text:</strong>
                          <span style={{ 
                            fontFamily: 'monospace', 
                            fontSize: '0.85rem',
                            maxHeight: '3rem',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis'
                          }}>
                            {entry.raw_text.substring(0, 150)}
                            {entry.raw_text.length > 150 && '...'}
                          </span>
                        </>
                      )}
                    </div>
                    
                    {entry.raw_text && entry.raw_text.length > 150 && (
                      <details style={{ marginTop: '0.5rem' }}>
                        <summary style={{ cursor: 'pointer', color: '#007bff', fontSize: '0.85rem' }}>
                          Show full OCR text
                        </summary>
                        <pre style={{ 
                          marginTop: '0.5rem', 
                          padding: '0.75rem', 
                          background: '#f8f9fa', 
                          borderRadius: '4px',
                          fontSize: '0.8rem',
                          overflow: 'auto',
                          maxHeight: '200px'
                        }}>
                          {entry.raw_text}
                        </pre>
                      </details>
                    )}
                  </div>
                  
                  <button
                    className="button button-danger"
                    onClick={() => handleDelete(entry.id)}
                    style={{ alignSelf: 'flex-start', whiteSpace: 'nowrap' }}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

