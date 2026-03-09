import React from 'react'
import { AlertTriangle, RefreshCw } from 'lucide-react'

export default function ErrorState({ message, onRetry }) {
    return (
        <div className="error-container">
            <div className="error-icon">
                <AlertTriangle size={40} strokeWidth={1.5} />
            </div>
            <div className="error-title">OCR Processing Failed</div>
            <div className="error-message">{message}</div>
            {onRetry && (
                <button className="btn btn-primary" onClick={onRetry}>
                    <RefreshCw size={16} />
                    Try Again
                </button>
            )}
        </div>
    )
}
