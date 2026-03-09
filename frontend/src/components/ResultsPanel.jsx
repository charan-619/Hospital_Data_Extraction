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

export default function ResultsPanel({ result, onNewUpload, showToast }) {
    const hasStructured = !!result.structured_data
    const [activeTab, setActiveTab] = useState(hasStructured ? 'structured' : 'rendered')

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

    // Filter tabs: only show Structured tab if data exists
    const visibleTabs = hasStructured ? TABS : TABS.filter(t => t.id !== 'structured')

    return (
        <div className="results-panel">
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
            <div className="results-body">
                {activeTab === 'structured' && hasStructured && (
                    <StructuredView data={result.structured_data} />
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