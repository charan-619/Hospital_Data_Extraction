import React, { useCallback } from 'react'
import {
    User, Hash, Calendar, MapPin, Stethoscope, Activity,
    Heart, Wind, Weight, Thermometer, ClipboardList,
    Lightbulb, CalendarCheck, FlaskConical, Pill, Plus, Trash2
} from 'lucide-react'

/**
 * Renders structured medical record data as organized, visually rich, editable cards.
 */
export default function StructuredView({ data, onChange }) {
    if (!data) return null

    const handleFieldChange = useCallback((fieldPath, value) => {
        if (!onChange) return
        
        const newData = { ...data }
        const parts = fieldPath.split('.')
        
        let current = newData
        for (let i = 0; i < parts.length - 1; i++) {
            if (!current[parts[i]]) current[parts[i]] = {}
            current = current[parts[i]]
        }
        current[parts[parts.length - 1]] = value
        
        onChange(newData)
    }, [data, onChange])

    const handleListItemChange = useCallback((listName, idx, value) => {
        if (!onChange) return
        const newData = { ...data }
        if (!newData[listName]) newData[listName] = []
        newData[listName][idx] = value
        onChange(newData)
    }, [data, onChange])
    
    const handleMedChange = useCallback((idx, field, value) => {
        if (!onChange) return
        const newData = { ...data }
        if (!newData.medications) newData.medications = []
        newData.medications[idx] = { ...newData.medications[idx], [field]: value }
        onChange(newData)
    }, [data, onChange])

    const handleAddMed = () => {
        if (!onChange) return
        const newData = { ...data }
        if (!newData.medications) newData.medications = []
        newData.medications.push({ sr: newData.medications.length + 1, drug_name: '' })
        onChange(newData)
    }

    const handleRemoveMed = (idx) => {
        if (!onChange) return
        const newData = { ...data }
        if (!newData.medications) newData.medications = []
        newData.medications.splice(idx, 1)
        onChange(newData)
    }

    // Combine age and sex for display, though backend separates them, the UI combines them
    // For editing we will edit them as a single string for simplicity or keep it separated
    let ageSexDisplay = data.age_sex || ''

    const patientFields = [
        { label: 'Patient Name', key: 'patient_name', value: data.patient_name || '', icon: User },
        { label: 'UHID', key: 'uhid', value: data.uhid || '', icon: Hash },
        { label: 'Prescription No', key: 'prescription_no', value: data.prescription_no || '', icon: Hash },
        { label: 'Age / Sex', key: 'age_sex', value: data.age_sex || '', icon: User },
        { label: 'Doctor Name', key: 'doctor_name', value: data.doctor_name || '', icon: Stethoscope },
        { label: 'Referred By', key: 'referred_by', value: data.referred_by || '', icon: User },
        { label: 'Facility', key: 'facility_name', value: data.facility_name || '', icon: MapPin },
        { label: 'Bill Date', key: 'bill_date', value: data.bill_date || '', icon: Calendar },
    ]

    const v = data.vitals || {}
    let bpDisplay = v.systolic_bp || ''

    const vitalItems = [
        { label: 'Blood Pressure', key: 'vitals.systolic_bp', value: bpDisplay, unit: 'mmHg', icon: Heart, color: '#ff6b6b' },
        { label: 'SpO₂', key: 'vitals.spo2', value: v.spo2 || '', unit: '%', icon: Wind, color: '#74b9ff' },
        { label: 'Pulse Rate', key: 'vitals.pulse_rate', value: v.pulse_rate || '', unit: '/min', icon: Activity, color: '#55efc4' },
        { label: 'Weight', key: 'vitals.weight', value: v.weight || '', unit: 'Kg', icon: Weight, color: '#ffeaa7' },
        { label: 'Temperature', key: 'vitals.temperature', value: v.temperature || '', unit: '°F', icon: Thermometer, color: '#fd79a8' },
    ]

    // Ensure array for mapping
    const adviceList = Array.isArray(data.lifestyle_advise) ? data.lifestyle_advise : []
    const medicationsList = Array.isArray(data.medications) ? data.medications : []

    return (
        <div className="structured-view">
            {/* ── Patient Information ── */}
            <div className="sv-card">
                <div className="sv-card-header">
                    <User size={16} />
                    <h3>Patient Information</h3>
                </div>
                <div className="sv-info-grid">
                    {patientFields.map((field, i) => {
                        const Icon = field.icon
                        return (
                            <div key={i} className="sv-info-item">
                                <div className="sv-info-label">
                                    <Icon size={12} />
                                    {field.label}
                                </div>
                                <input 
                                    className="sv-editable-input" 
                                    value={field.value} 
                                    onChange={(e) => handleFieldChange(field.key, e.target.value)}
                                    placeholder="Enter value"
                                />
                            </div>
                        )
                    })}
                </div>
                <div className="sv-address">
                    <div className="sv-info-label"><MapPin size={12} /> Address</div>
                    <textarea 
                        className="sv-editable-textarea"
                        value={data.address || ''}
                        onChange={(e) => handleFieldChange('address', e.target.value)}
                        placeholder="Enter address"
                        rows={2}
                    />
                </div>
            </div>

            {/* ── Vitals ── */}
            <div className="sv-card">
                <div className="sv-card-header">
                    <Activity size={16} />
                    <h3>Vitals</h3>
                </div>
                <div className="sv-vitals-grid">
                    {vitalItems.map((vital, i) => {
                        const Icon = vital.icon
                        return (
                            <div key={i} className="sv-vital-box" style={{ '--vital-color': vital.color }}>
                                <div className="sv-vital-icon">
                                    <Icon size={18} />
                                </div>
                                <div className="sv-vital-input-group">
                                    <input 
                                        className="sv-vital-input"
                                        value={vital.value}
                                        onChange={(e) => handleFieldChange(vital.key, e.target.value)}
                                        placeholder="-"
                                    />
                                    <span className="sv-vital-unit">{vital.unit}</span>
                                </div>
                                <div className="sv-vital-label">{vital.label}</div>
                            </div>
                        )
                    })}
                </div>
            </div>

            {/* ── Clinical Notes ── */}
            <div className="sv-card">
                <div className="sv-card-header">
                    <ClipboardList size={16} />
                    <h3>Clinical Notes</h3>
                </div>
                <div className="sv-notes-grid">
                    <div className="sv-note-block">
                        <div className="sv-note-title">
                            <Stethoscope size={13} /> Physical Examination
                        </div>
                        <textarea 
                            className="sv-editable-textarea"
                            value={data.physical_examination || ''}
                            onChange={(e) => handleFieldChange('physical_examination', e.target.value)}
                            placeholder="Examination details..."
                            rows={3}
                        />
                    </div>
                    
                    <div className="sv-note-block">
                        <div className="sv-note-title">
                            <FlaskConical size={13} /> Recent Investigation
                        </div>
                        <textarea 
                            className="sv-editable-textarea"
                            value={data.recent_investigation || ''}
                            onChange={(e) => handleFieldChange('recent_investigation', e.target.value)}
                            placeholder="Investigation details..."
                            rows={3}
                        />
                    </div>
                    
                    <div className="sv-note-block">
                        <div className="sv-note-title">
                            <Lightbulb size={13} /> Lifestyle Advice
                        </div>
                        <textarea 
                            className="sv-editable-textarea"
                            value={(data.lifestyle_advise || []).join('\n')}
                            onChange={(e) => handleFieldChange('lifestyle_advise', e.target.value.split('\n'))}
                            placeholder="Advice (one per line)..."
                            rows={3}
                        />
                    </div>
                    
                    <div className="sv-note-block sv-next-visit">
                        <div className="sv-note-title">
                            <CalendarCheck size={13} /> Next Visit
                        </div>
                        <input 
                            className="sv-editable-input sv-date-highlight"
                            value={data.next_visit_date || ''}
                            onChange={(e) => handleFieldChange('next_visit_date', e.target.value)}
                            placeholder="DD-Mon-YYYY"
                            style={{ textAlign: 'center' }}
                        />
                    </div>
                </div>
            </div>

            {/* ── Medication Table ── */}
            <div className="sv-card">
                <div className="sv-card-header" style={{ display: 'flex', justifyContent: 'space-between', width: '100%' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Pill size={16} />
                        <h3>Medication</h3>
                        <span className="sv-badge">{medicationsList.length} drugs</span>
                    </div>
                    <button className="btn-icon" onClick={handleAddMed} title="Add Medication">
                        <Plus size={14} />
                    </button>
                </div>
                <div className="sv-table-wrapper">
                    <table className="sv-med-table">
                        <thead>
                            <tr>
                                <th style={{ width: '40px' }}>Sr.</th>
                                <th>Drug Name</th>
                                <th>Route</th>
                                <th>Dose</th>
                                <th>Frequency</th>
                                <th>Duration</th>
                                <th>Remarks</th>
                                <th style={{ width: '30px' }}></th>
                            </tr>
                        </thead>
                        <tbody>
                            {medicationsList.length === 0 && (
                                <tr>
                                    <td colSpan="8" style={{ textAlign: 'center', color: '#a0a0b8' }}>No medications listed.</td>
                                </tr>
                            )}
                            {medicationsList.map((med, i) => (
                                <tr key={i}>
                                    <td className="sv-td-center">
                                        <input className="sv-cell-input" style={{ textAlign: 'center' }} value={med.sr || ''} onChange={(e) => handleMedChange(i, 'sr', e.target.value)} />
                                    </td>
                                    <td className="sv-td-drug">
                                        <input className="sv-cell-input bold" value={med.drug_name || ''} onChange={(e) => handleMedChange(i, 'drug_name', e.target.value)} placeholder="Drug name" />
                                    </td>
                                    <td><input className="sv-cell-input" value={med.route || ''} onChange={(e) => handleMedChange(i, 'route', e.target.value)} /></td>
                                    <td><input className="sv-cell-input" value={med.dose || ''} onChange={(e) => handleMedChange(i, 'dose', e.target.value)} /></td>
                                    <td><input className="sv-cell-input" value={med.frequency || ''} onChange={(e) => handleMedChange(i, 'frequency', e.target.value)} /></td>
                                    <td><input className="sv-cell-input" value={med.duration || ''} onChange={(e) => handleMedChange(i, 'duration', e.target.value)} /></td>
                                    <td className="sv-td-remarks"><input className="sv-cell-input" value={med.remarks || ''} onChange={(e) => handleMedChange(i, 'remarks', e.target.value)} /></td>
                                    <td>
                                        <button className="btn-icon" style={{ padding: '4px', color: '#ff6b6b' }} onClick={() => handleRemoveMed(i)} title="Remove">
                                            <Trash2 size={14} />
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    )
}