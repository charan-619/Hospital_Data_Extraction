import { Clock, FileText, Trash2, ChevronLeft, ChevronRight } from 'lucide-react'

function formatTime(isoString) {
    const d = new Date(isoString)
    const now = new Date()
    const diff = now - d

    if (diff < 60_000) return 'Just now'
    if (diff < 3_600_000) return `${Math.floor(diff / 60_000)}m ago`
    if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)}h ago`
    return d.toLocaleDateString()
}

function formatSize(bytes) {
    if (!bytes) return ''
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function Sidebar({ history, activeId, onSelect, onClear, isCollapsed, onToggle }) {
    return (
        <aside className={`sidebar ${isCollapsed ? 'collapsed' : ''}`}>
            <div className="sidebar-header">
                {!isCollapsed && (
                    <div className="sidebar-title">
                        <span>History</span>
                        {history.length > 0 && (
                            <span className="sidebar-count">{history.length}</span>
                        )}
                    </div>
                )}
                <button className="sidebar-toggle-btn" onClick={onToggle} title={isCollapsed ? "Expand Sidebar" : "Collapse Sidebar"}>
                    {isCollapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
                </button>
            </div>

            <div className="sidebar-list">
                {history.length === 0 ? (
                    <div className="sidebar-empty">
                        <div className="sidebar-empty-icon">
                            <FileText size={isCollapsed ? 20 : 32} />
                        </div>
                        {!isCollapsed && (
                            <>
                                <div>No documents processed yet</div>
                                <div style={{ marginTop: 4, fontSize: 12 }}>
                                    Upload a document to get started
                                </div>
                            </>
                        )}
                    </div>
                ) : (
                    history.map(item => (
                        <div
                            key={item.id}
                            className={`sidebar-item ${activeId === item.id ? 'active' : ''}`}
                            onClick={() => onSelect(item)}
                            title={isCollapsed ? item.filename : ''}
                        >
                            <div className="sidebar-item-icon">
                                <FileText size={isCollapsed ? 20 : 16} />
                            </div>
                            {!isCollapsed && (
                                <div className="sidebar-item-content">
                                    <div className="sidebar-item-name">{item.filename}</div>
                                    <div className="sidebar-item-meta">
                                        <span className="sidebar-item-time">
                                            <Clock size={10} />
                                            {formatTime(item.uploadedAt)}
                                        </span>
                                        {item.processing_time && (
                                            <span>{item.processing_time}s</span>
                                        )}
                                        {item.pages && (
                                            <span>{item.pages} {item.pages > 1 ? 'pages' : 'page'}</span>
                                        )}
                                    </div>
                                </div>
                            )}
                        </div>
                    ))
                )}
            </div>

            {history.length > 0 && !isCollapsed && (
                <div className="sidebar-footer">
                    <button className="sidebar-clear-btn" onClick={onClear}>
                        <Trash2 size={12} />
                        Clear History
                    </button>
                </div>
            )}
        </aside>
    )
}
