import { useState } from 'react';

// ── Recursive data renderer ─────────────────────────────────────────────────
function DataRenderer({ data, depth = 0 }) {
    if (data === null || data === undefined || data === '') {
        return <span className="cr-na">—</span>;
    }

    if (typeof data === 'string' || typeof data === 'number' || typeof data === 'boolean') {
        return <span className="data-value">{String(data)}</span>;
    }

    if (Array.isArray(data)) {
        if (data.length === 0) return <span className="cr-na">Empty</span>;

        // Array of objects → render as table
        if (typeof data[0] === 'object' && data[0] !== null) {
            const keys = [...new Set(data.flatMap(item =>
                typeof item === 'object' && item !== null ? Object.keys(item) : []
            ))];
            if (keys.length > 0) {
                return (
                    <div className="cr-field-table-wrap">
                        <table className="cr-field-table">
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
                                            <td key={key}>
                                                {row[key] !== undefined && row[key] !== null
                                                    ? (typeof row[key] === 'object'
                                                        ? <DataRenderer data={row[key]} depth={depth + 1} />
                                                        : String(row[key]))
                                                    : '—'}
                                            </td>
                                        ))}
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                );
            }
        }

        // Simple array → bullet list
        return (
            <ul className="cr-data-list">
                {data.map((item, i) => (
                    <li key={i}><DataRenderer data={item} depth={depth + 1} /></li>
                ))}
            </ul>
        );
    }

    if (typeof data === 'object') {
        return (
            <div className="cr-data-object" style={{ paddingLeft: depth > 0 ? '0.75rem' : 0 }}>
                {Object.entries(data).map(([key, value]) => (
                    <div key={key} className="cr-data-row">
                        <span className="cr-data-key">{formatKey(key)}</span>
                        <span className="cr-data-value-wrap"><DataRenderer data={value} depth={depth + 1} /></span>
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

// ── Dynamic section card ──────────────────────────────────────────────────────
function SectionCard({ title, data, accentColor, icon }) {
    const [open, setOpen] = useState(true);
    return (
        <div className="cr-card" style={{ '--card-accent': accentColor }}>
            <button className="cr-card-header cr-dynamic-header" onClick={() => setOpen(o => !o)}>
                {icon && <span className="cr-card-icon">{icon}</span>}
                <span className="cr-card-title">{formatKey(title)}</span>
                <span className="cr-card-chevron">{open ? '▾' : '▸'}</span>
            </button>
            {open && (
                <div className="cr-card-body">
                    <DataRenderer data={data} />
                </div>
            )}
        </div>
    );
}

// Accent colors that cycle through sections
const ACCENT_COLORS = [
    '#3b82f6', '#8b5cf6', '#14b8a6', '#22c55e',
    '#f97316', '#6366f1', '#ef4444', '#ec4899',
    '#06b6d4', '#84cc16', '#eab308', '#a855f7',
];

// ── Main component ────────────────────────────────────────────────────────────
export default function ComplianceReport({ result }) {
    const data = result?.data || result;
    const formattedData = data?.formatted_data;
    const complianceReport = data?.compliance_report;
    const sectionIcons = complianceReport?.section_icons || {};

    if (!formattedData || typeof formattedData !== 'object') return null;

    // Get all sections — each top-level key becomes a card
    const sections = Object.entries(formattedData).filter(([, value]) => {
        if (value === null || value === undefined) return false;
        if (Array.isArray(value) && value.length === 0) return false;
        if (typeof value === 'object' && !Array.isArray(value) && Object.keys(value).length === 0) return false;
        return true;
    });

    if (sections.length === 0) return null;

    return (
        <div className="compliance-report">
            <div className="cr-cards">
                {sections.map(([sectionName, sectionData], index) => (
                    <SectionCard
                        key={sectionName}
                        title={sectionName}
                        data={sectionData}
                        accentColor={ACCENT_COLORS[index % ACCENT_COLORS.length]}
                        icon={sectionIcons[sectionName] || '📄'}
                    />
                ))}
            </div>
        </div>
    );
}
