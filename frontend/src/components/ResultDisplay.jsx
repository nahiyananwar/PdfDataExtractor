import { useState } from 'react';

export default function ResultDisplay({ result }) {
    const data = result?.data || result;
    const formattedData = data?.formatted_data || {};
    const documentType = data?.document_type || 'Unknown';

    const nonEmptySections = Object.entries(formattedData).filter(([, val]) => {
        if (val === null || val === undefined) return false;
        if (Array.isArray(val) && val.length === 0) return false;
        if (typeof val === 'object' && !Array.isArray(val) && Object.keys(val).length === 0) return false;
        return true;
    });

    if (nonEmptySections.length === 0) {
        return (
            <div className="result-empty">
                <span className="empty-icon">📭</span>
                <p>No structured data could be extracted from this document.</p>
            </div>
        );
    }

    return (
        <div className="result-display">
            <div className="result-header">
                <h3>Extracted Data</h3>
                <span className="doc-type-badge">{documentType}</span>
            </div>

            <div className="sections-grid">
                {nonEmptySections.map(([sectionName, sectionData]) => (
                    <CollapsibleSection
                        key={sectionName}
                        title={sectionName}
                        data={sectionData}
                    />
                ))}
            </div>
        </div>
    );
}

function CollapsibleSection({ title, data }) {
    const [isOpen, setIsOpen] = useState(true);

    const isEmpty = data === null || data === undefined ||
        (Array.isArray(data) && data.length === 0) ||
        (typeof data === 'object' && !Array.isArray(data) && Object.keys(data).length === 0);

    return (
        <div className={`section-card ${isOpen ? 'open' : 'collapsed'}`}>
            <button className="section-toggle" onClick={() => setIsOpen(!isOpen)}>
                <span className="section-title">{title}</span>
                <span className="toggle-icon">{isOpen ? '▾' : '▸'}</span>
            </button>

            {isOpen && (
                <div className="section-body">
                    {isEmpty ? (
                        <p className="empty-section">No data in this section</p>
                    ) : (
                        <DataRenderer data={data} />
                    )}
                </div>
            )}
        </div>
    );
}

function DataRenderer({ data, depth = 0 }) {
    if (data === null || data === undefined) {
        return <span className="data-null">—</span>;
    }

    if (typeof data === 'string' || typeof data === 'number' || typeof data === 'boolean') {
        return <span className="data-value">{String(data)}</span>;
    }

    if (Array.isArray(data)) {
        if (data.length === 0) return <span className="data-null">Empty</span>;

        // If array of objects, render as table
        if (typeof data[0] === 'object' && data[0] !== null) {
            const keys = [...new Set(data.flatMap(item => Object.keys(item)))];
            return (
                <div className="data-table-wrapper">
                    <table className="data-table">
                        <thead>
                            <tr>
                                {keys.map(key => (
                                    <th key={key}>{formatKey(key)}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {data.map((row, i) => (
                                <tr key={i}>
                                    {keys.map(key => (
                                        <td key={key}>{row[key] !== undefined ? String(row[key]) : '—'}</td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            );
        }

        // Simple array
        return (
            <ul className="data-list">
                {data.map((item, i) => (
                    <li key={i}><DataRenderer data={item} depth={depth + 1} /></li>
                ))}
            </ul>
        );
    }

    if (typeof data === 'object') {
        return (
            <div className="data-object" style={{ paddingLeft: depth > 0 ? '1rem' : 0 }}>
                {Object.entries(data).map(([key, value]) => (
                    <div key={key} className="data-row">
                        <span className="data-key">{formatKey(key)}</span>
                        <DataRenderer data={value} depth={depth + 1} />
                    </div>
                ))}
            </div>
        );
    }

    return <span>{String(data)}</span>;
}

function formatKey(key) {
    return key
        .replace(/_/g, ' ')
        .replace(/\b\w/g, c => c.toUpperCase());
}
