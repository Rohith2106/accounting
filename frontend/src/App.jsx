import React, { useState } from 'react'
import './index.css'
import UploadParse from './components/UploadParse'
import ClassifyPost from './components/ClassifyPost'
import Reconcile from './components/Reconcile'
import Audit from './components/Audit'
import Duplicates from './components/Duplicates'
import Chat from './components/Chat'
import Ledger from './components/Ledger'

function App() {
  const [activeTab, setActiveTab] = useState('upload')

  const tabs = [
    { id: 'upload', label: 'Upload & Parse' },
    { id: 'classify', label: 'Classify & Post' },
    { id: 'ledger', label: 'Ledger' },
    { id: 'reconcile', label: 'Reconcile' },
    { id: 'audit', label: 'Audit' },
    { id: 'duplicates', label: 'Duplicates' },
    { id: 'chat', label: 'Chat' },
  ]

  return (
    <div className="container">
      <div className="header">
        <h1>Accounting AI</h1>
        <p>Automated accounting with AI-powered parsing, classification, and reconciliation</p>
      </div>

      <div className="nav">
        {tabs.map(tab => (
          <button
            key={tab.id}
            className={activeTab === tab.id ? 'active' : ''}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'upload' && <UploadParse />}
      {activeTab === 'classify' && <ClassifyPost />}
      {activeTab === 'ledger' && <Ledger />}
      {activeTab === 'reconcile' && <Reconcile />}
      {activeTab === 'audit' && <Audit />}
      {activeTab === 'duplicates' && <Duplicates />}
      {activeTab === 'chat' && <Chat />}
    </div>
  )
}

export default App
