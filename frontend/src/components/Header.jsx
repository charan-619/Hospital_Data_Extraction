import React from 'react'
import { Sparkles } from 'lucide-react'

export default function Header() {
    return (
        <header className="header">
            <div className="header-brand">
                <div className="header-logo">
                    <Sparkles size={20} />
                </div>
                <div>
                    <div className="header-title">OCR Extractor</div>
                    <div className="header-subtitle">AI-Powered Text Extraction</div>
                </div>
            </div>

            <div className="header-actions">
                <div className="header-badge live">
                    <span className="badge-dot" />
                    Ready
                </div>
            </div>
        </header>
    )
}
