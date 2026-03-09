import React from 'react'

export default function LoadingState({ filename }) {
    return (
        <div className="loading-container">
            <div className="loading-spinner" />
            <div className="loading-text">
                Processing document<span className="loading-dots"></span>
            </div>
            <div className="loading-subtext">
                {filename
                    ? `Extracting text from ${filename}`
                    : 'Analyzing your document'}
            </div>
        </div>
    )
}
