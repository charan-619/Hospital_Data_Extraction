import React, { useState } from 'react'
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut, RotateCcw } from 'lucide-react'

export default function DocumentViewer({ imageUrls, filename }) {
    const [currentPage, setCurrentPage] = useState(0)
    const [zoom, setZoom] = useState(1)

    const hasImages = imageUrls && imageUrls.length > 0
    const totalPages = imageUrls?.length || 0

    const handlePrev = () => setCurrentPage(prev => Math.max(0, prev - 1))
    const handleNext = () => setCurrentPage(prev => Math.min(totalPages - 1, prev + 1))
    const handleResetZoom = () => setZoom(1)

    if (!hasImages) {
        return (
            <div className="document-viewer-container" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%' }}>
                <div className="document-viewer-header">
                    <span className="document-viewer-title">{filename || 'Document Preview'}</span>
                </div>
                <div className="document-viewer-body viewer-empty" style={{ textAlign: 'center', padding: '40px' }}>
                    <div style={{ color: 'var(--text-muted)', marginBottom: '12px' }}>Preview images not found.</div>
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', opacity: 0.7 }}>
                        This may happen if the backend server needs a restart to pick up the latest code.
                    </div>
                </div>
            </div>
        )
    }

    const currentUrl = imageUrls[currentPage]

    return (
        <div className="document-viewer-container" style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%' }}>
            <div className="document-viewer-header">
                <div className="document-viewer-title-group">
                    <span className="document-viewer-title">{filename}</span>
                    {totalPages > 1 && (
                        <span className="page-badge">Page {currentPage + 1} of {totalPages}</span>
                    )}
                </div>
                <div className="document-viewer-controls">
                    <button className="control-btn" onClick={() => setZoom(z => Math.max(0.4, z - 0.2))} title="Zoom Out">
                        <ZoomOut size={16} />
                    </button>
                    <button className="control-btn zoom-text" onClick={handleResetZoom} title="Reset">
                        {Math.round(zoom * 100)}%
                    </button>
                    <button className="control-btn" onClick={() => setZoom(z => Math.min(3, z + 0.2))} title="Zoom In">
                        <ZoomIn size={16} />
                    </button>
                    <button className="control-btn" onClick={handleResetZoom} title="Reset View">
                        <RotateCcw size={16} />
                    </button>
                </div>
            </div>
            
            <div className="document-viewer-body" style={{ flex: 1, position: 'relative', overflow: 'auto' }}>
                <div 
                    className="image-viewport" 
                    style={{ 
                        display: 'flex', 
                        alignItems: 'center', 
                        justifyContent: 'center', 
                        minHeight: '100%',
                        padding: '20px'
                    }}
                >
                    <img 
                        src={currentUrl} 
                        alt={`Page ${currentPage + 1}`} 
                        className="viewer-image"
                        style={{ 
                            transform: `scale(${zoom})`,
                            transition: 'transform 0.2s ease-out',
                            boxShadow: '0 4px 20px rgba(0,0,0,0.5)',
                            backgroundColor: '#fff'
                        }} 
                    />
                </div>
                
                {totalPages > 1 && (
                    <div className="page-nav-overlay">
                        <button 
                            className={`nav-btn prev ${currentPage === 0 ? 'disabled' : ''}`} 
                            disabled={currentPage === 0} 
                            onClick={handlePrev}
                        >
                            <ChevronLeft size={32} />
                        </button>
                        <button 
                            className={`nav-btn next ${currentPage === totalPages - 1 ? 'disabled' : ''}`} 
                            disabled={currentPage === totalPages - 1} 
                            onClick={handleNext}
                        >
                            <ChevronRight size={32} />
                        </button>
                    </div>
                )}
            </div>
            
            {totalPages > 1 && (
                <div className="document-viewer-footer">
                    <div className="page-indicator-dots">
                        {imageUrls.map((_, i) => (
                            <div 
                                key={i} 
                                className={`dot ${i === currentPage ? 'active' : ''}`}
                                onClick={() => setCurrentPage(i)}
                            />
                        ))}
                    </div>
                </div>
            )}
        </div>
    )
}
