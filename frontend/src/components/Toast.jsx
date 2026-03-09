import React from 'react'

export default function Toast({ message, icon }) {
    return (
        <div className="toast">
            {icon && <span>{icon}</span>}
            {message}
        </div>
    )
}
