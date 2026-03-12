import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeRaw from 'rehype-raw'
import {
    CheckCircle, Clock, Globe, FileText, Code, Eye,
    Copy, Download, ArrowLeft, Layers, LayoutDashboard
} from 'lucide-react'
import StructuredView from './StructuredView'

const TABS = [
    { id: 'structured', label: 'Structured', icon: LayoutDashboard },
    { id: 'rendered', label: 'Rendered', icon: Eye },
    { id: 'raw', label: 'Raw Text', icon: FileText },
    { id: 'json', label: 'JSON', icon: Code },
]

export default function ResultsPanel({ result, onNewUpload, onSaveEdits, showToast }) {
    const hasStructured = !!result.structured_data
    const [activeTab, setActiveTab] = useState(hasStructured ? 'structured' : 'rendered')
    
    // We keep a local copy of structured data being edited
    const [editedData, setEditedData] = useState(result.structured_data || null)
    const [isSaving, setIsSaving] = useState(false)

    // Safely derive a plain string for copy/download/render/raw tabs.
    // If the API returned JSON (structured), fall back to stringifying it.
    const rawValue = result.markdown || result.text
    const displayText = typeof rawValue === 'string'
        ? rawValue
        : rawValue != null
            ? JSON.stringify(rawValue, null, 2)
            : result.structured_data
                ? JSON.stringify(result.structured_data, null, 2)
                : ''

    const isJsonFallback = typeof rawValue !== 'string'

    const handleCopy = () => {
        navigator.clipboard.writeText(displayText).then(() => {
            showToast('Copied to clipboard!', '✓')
        })
    }

    const handleDownload = () => {
        const ext = isJsonFallback ? 'json' : 'md'
        const mime = isJsonFallback ? 'application/json' : 'text/markdown'
        const blob = new Blob([displayText], { type: mime })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `${result.filename?.replace(/\.[^/.]+$/, '') || 'output'}_ocr.${ext}`
        a.click()
        URL.revokeObjectURL(url)
        showToast('File downloaded!', '↓')
    }

    const handleSaveAndExport = async () => {
        setIsSaving(true)
        try {
            // 1. Save local edits to the parent state (history)
            onSaveEdits(editedData)
            
            // 2. Fetch the PDF from the backend
            const response = await fetch('/api/export-pdf', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(editedData),
            })

            if (!response.ok) {
                const errData = await response.json().catch(() => ({}))
                throw new Error(errData.detail || 'Failed to generate PDF')
            }

            // Verify content type to avoid downloading error messages as PDFs
            const contentType = response.headers.get('content-type')
            if (!contentType || !contentType.includes('application/pdf')) {
                const text = await response.text()
                console.error('Server error response:', text)
                throw new Error('Invalid response from server. Check console for details.')
            }

            const blob = await response.blob()
            const url = window.URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            const filename = `Medical_Record_${editedData.patient_name || 'Export'}.pdf`
            a.download = filename.replace(/[<>:"/\\|?*]/g, '_') // basic sanitization
            document.body.appendChild(a)
            a.click()
            window.URL.revokeObjectURL(url)
            document.body.removeChild(a)

            showToast('PDF Exported!', '↓')
            
        } catch(err) {
            console.error(err)
            showToast('Export failed', 'x')
        } finally {
            setIsSaving(false)
        }
    }

    // Filter tabs: only show Structured tab if data exists
    const visibleTabs = hasStructured ? TABS : TABS.filter(t => t.id !== 'structured')

    return (
        <div className="results-panel" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
            {/* Header */}
            <div className="results-header">
                <div className="results-header-left">
                    <div className="results-tag">
                        <CheckCircle size={12} />
                        Complete
                    </div>
                    <div className="results-meta">
                        {result.processing_time && (
                            <span><Clock size={11} /> {result.processing_time}s</span>
                        )}
                        {result.pages && (
                            <span><Layers size={11} /> {result.pages} {result.pages > 1 ? 'pages' : 'page'}</span>
                        )}
                        {result.language && (
                            <span><Globe size={11} /> {result.language.toUpperCase()}</span>
                        )}
                        {result.confidence && (
                            <span>{Math.round(result.confidence * 100)}% confidence</span>
                        )}
                    </div>
                </div>

                <div className="results-header-actions">
                    <button
                        className="btn btn-ghost"
                        title="Copy text"
                        onClick={handleCopy}
                    >
                        <Copy size={16} />
                    </button>
                    <button
                        className="btn btn-ghost"
                        title="Download"
                        onClick={handleDownload}
                    >
                        <Download size={16} />
                    </button>
                    <button
                        className="btn btn-secondary btn-sm"
                        onClick={onNewUpload}
                    >
                        <ArrowLeft size={14} />
                        New Upload
                    </button>
                    {activeTab === 'structured' && hasStructured && (
                        <button 
                            className="btn btn-primary btn-sm"
                            onClick={handleSaveAndExport}
                            disabled={isSaving}
                            style={{ marginLeft: 8 }}
                        >
                            {isSaving ? 'Exporting...' : 'Save & Export PDF'}
                        </button>
                    )}
                </div>
            </div>

            {/* Tabs */}
            <div className="results-tabs">
                {visibleTabs.map(tab => {
                    const Icon = tab.icon
                    return (
                        <button
                            key={tab.id}
                            className={`results-tab ${activeTab === tab.id ? 'active' : ''}`}
                            onClick={() => setActiveTab(tab.id)}
                        >
                            <Icon size={14} />
                            {tab.label}
                        </button>
                    )
                })}
            </div>

            {/* Body */}
            <div className="results-body" style={{ flex: 1, overflowY: 'auto', minHeight: 0 }}>
                {activeTab === 'structured' && hasStructured && (
                    <StructuredView 
                        data={editedData} 
                        onChange={setEditedData}
                    />
                )}

                {activeTab === 'rendered' && (
                    <div className="markdown-content document-view">
                        <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>
                            {displayText || '*No text extracted*'}
                        </ReactMarkdown>
                    </div>
                )}

                {activeTab === 'raw' && (
                    <pre className="raw-text-content">
                        {displayText || 'No text extracted'}
                    </pre>
                )}

                {activeTab === 'json' && (
                    <pre className="json-content">
                        {JSON.stringify(result, null, 2)}
                    </pre>
                )}
            </div>
        </div>
    )
}