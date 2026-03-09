import React, { useState, useCallback } from 'react'
import Header from './components/Header'
import Sidebar from './components/Sidebar'
import FileUpload from './components/FileUpload'
import ResultsPanel from './components/ResultsPanel'
import LoadingState from './components/LoadingState'
import ErrorState from './components/ErrorState'
import Toast from './components/Toast'

export default function App() {
    // -- State --
    const [file, setFile] = useState(null)
    const [result, setResult] = useState(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)
    const [history, setHistory] = useState([])
    const [activeHistoryId, setActiveHistoryId] = useState(null)
    const [toast, setToast] = useState(null)

    // -- Show toast --
    const showToast = useCallback((message, icon) => {
        setToast({ message, icon })
        setTimeout(() => setToast(null), 2500)
    }, [])

    // -- Upload & OCR --
    const handleUpload = useCallback(async () => {
        if (!file) return

        setLoading(true)
        setError(null)
        setResult(null)
        setActiveHistoryId(null)

        const formData = new FormData()
        formData.append('file', file)

        try {
            const res = await fetch('/api/ocr?output_format=markdown', {
                method: 'POST',
                body: formData,
            })

            if (!res.ok) {
                const errData = await res.json().catch(() => ({}))
                throw new Error(errData.detail || `Server error: ${res.status}`)
            }

            const data = await res.json()
            const newEntry = {
                ...data,
                uploadedAt: new Date().toISOString(),
            }

            setResult(newEntry)
            setHistory(prev => [newEntry, ...prev])
            setActiveHistoryId(newEntry.id)
        } catch (err) {
            setError(err.message || 'Something went wrong. Please try again.')
        } finally {
            setLoading(false)
        }
    }, [file])

    // -- View history item --
    const handleHistorySelect = useCallback((item) => {
        setResult(item)
        setActiveHistoryId(item.id)
        setError(null)
        setFile(null)
    }, [])

    // -- Clear history --
    const handleClearHistory = useCallback(() => {
        setHistory([])
        setActiveHistoryId(null)
    }, [])

    // -- Reset to upload new --
    const handleNewUpload = useCallback(() => {
        setFile(null)
        setResult(null)
        setError(null)
        setActiveHistoryId(null)
    }, [])

    return (
        <>
            <div className="app-bg" />
            <div className="app-layout">
                <Sidebar
                    history={history}
                    activeId={activeHistoryId}
                    onSelect={handleHistorySelect}
                    onClear={handleClearHistory}
                />

                <div className="main-content">
                    <Header />

                    <div className="content-area">
                        {/* Upload zone */}
                        {!result && !loading && (
                            <FileUpload
                                file={file}
                                onFileSelect={setFile}
                                onUpload={handleUpload}
                                onRemoveFile={() => setFile(null)}
                            />
                        )}

                        {/* Loading state */}
                        {loading && <LoadingState filename={file?.name} />}

                        {/* Error state */}
                        {error && !loading && (
                            <ErrorState message={error} onRetry={handleUpload} />
                        )}

                        {/* Results */}
                        {result && !loading && (
                            <ResultsPanel
                                result={result}
                                onNewUpload={handleNewUpload}
                                showToast={showToast}
                            />
                        )}
                    </div>
                </div>
            </div>

            {toast && <Toast message={toast.message} icon={toast.icon} />}
        </>
    )
}
