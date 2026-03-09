import React, { useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, Image, X, Send } from 'lucide-react'

const ACCEPT = {
    'image/jpeg': ['.jpg', '.jpeg'],
    'image/png': ['.png'],
    'image/webp': ['.webp'],
    'image/tiff': ['.tiff', '.tif'],
    'image/bmp': ['.bmp'],
    'application/pdf': ['.pdf'],
}

function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function getFileIcon(file) {
    if (!file) return FileText
    if (file.type === 'application/pdf') return FileText
    return Image
}

export default function FileUpload({ file, onFileSelect, onUpload, onRemoveFile }) {
    const onDrop = useCallback((accepted) => {
        if (accepted.length > 0) {
            onFileSelect(accepted[0])
        }
    }, [onFileSelect])

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: ACCEPT,
        maxFiles: 1,
        maxSize: 20 * 1024 * 1024,
        multiple: false,
    })

    const FileIcon = getFileIcon(file)

    return (
        <div>
            {/* Drag & Drop Zone */}
            {!file && (
                <div
                    {...getRootProps()}
                    className={`upload-zone ${isDragActive ? 'active' : ''}`}
                >
                    <input {...getInputProps()} />
                    <div className="upload-icon">
                        <Upload size={48} strokeWidth={1.5} />
                    </div>
                    <div className="upload-title">
                        {isDragActive
                            ? 'Drop your document here...'
                            : 'Upload a Document'}
                    </div>
                    <div className="upload-subtitle">
                        Drag & drop your file here, or click to browse
                    </div>
                    <div className="upload-formats">
                        {['JPG', 'PNG', 'WebP', 'TIFF', 'BMP', 'PDF'].map(fmt => (
                            <span key={fmt} className="format-tag">{fmt}</span>
                        ))}
                    </div>
                </div>
            )}

            {/* File Preview */}
            {file && (
                <div className="file-preview">
                    <div className="file-preview-icon">
                        <FileIcon size={22} />
                    </div>
                    <div className="file-preview-info">
                        <div className="file-preview-name">{file.name}</div>
                        <div className="file-preview-size">
                            {formatBytes(file.size)} · {file.type.split('/')[1]?.toUpperCase()}
                        </div>
                    </div>
                    <div className="file-preview-actions">
                        <button
                            className="btn btn-ghost"
                            onClick={onRemoveFile}
                            title="Remove file"
                        >
                            <X size={18} />
                        </button>
                        <button
                            className="btn btn-primary"
                            onClick={onUpload}
                        >
                            <Send size={16} />
                            Extract Text
                        </button>
                    </div>
                </div>
            )}
        </div>
    )
}
