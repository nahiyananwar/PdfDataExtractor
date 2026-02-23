import { useCallback, useRef, useState } from 'react';

const MAX_SIZE = 50 * 1024 * 1024; // 50 MB

export default function FileUpload({ onFilesChange, files = [], disabled }) {
    const inputRef = useRef(null);
    const [isDragging, setIsDragging] = useState(false);

    const mergeFiles = useCallback((incoming, existing) => {
        const names = new Set(existing.map(f => f.name));
        const added = [];
        const rejected = [];

        for (const f of incoming) {
            if (!f.name.toLowerCase().endsWith('.pdf')) {
                rejected.push(`${f.name} (not a PDF)`);
            } else if (f.size > MAX_SIZE) {
                rejected.push(`${f.name} (exceeds 50MB)`);
            } else if (names.has(f.name)) {
                // skip duplicate
            } else {
                names.add(f.name);
                added.push(f);
            }
        }

        if (rejected.length) alert(`Skipped:\n${rejected.join('\n')}`);
        return [...existing, ...added];
    }, []);

    const handleDrop = useCallback((e) => {
        e.preventDefault();
        setIsDragging(false);
        if (disabled) return;
        const dropped = Array.from(e.dataTransfer.files);
        onFilesChange(mergeFiles(dropped, files));
    }, [disabled, files, mergeFiles, onFilesChange]);

    const handleDragOver = useCallback((e) => {
        e.preventDefault();
        if (!disabled) setIsDragging(true);
    }, [disabled]);

    const handleDragLeave = useCallback(() => setIsDragging(false), []);

    const handleClick = useCallback(() => {
        if (!disabled) inputRef.current?.click();
    }, [disabled]);

    const handleChange = useCallback((e) => {
        const selected = Array.from(e.target.files || []);
        onFilesChange(mergeFiles(selected, files));
        e.target.value = '';
    }, [files, mergeFiles, onFilesChange]);

    const removeFile = useCallback((name, e) => {
        e.stopPropagation();
        onFilesChange(files.filter(f => f.name !== name));
    }, [files, onFilesChange]);

    const formatSize = (bytes) => {
        if (bytes < 1024) return `${bytes} B`;
        if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    };

    const dropZoneClass = [
        'file-upload',
        isDragging ? 'dragging' : '',
        files.length > 0 ? 'has-file' : '',
        disabled ? 'disabled' : '',
    ].filter(Boolean).join(' ');

    return (
        <div className="file-upload-wrapper">
            {/* Drop zone */}
            <div
                className={dropZoneClass}
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onClick={handleClick}
            >
                <input
                    ref={inputRef}
                    type="file"
                    accept=".pdf"
                    multiple
                    onChange={handleChange}
                    hidden
                />

                <div className="upload-prompt">
                    <div className="upload-icon">
                        <svg width="40" height="40" viewBox="0 0 48 48" fill="none">
                            <path d="M24 4L14 16H20V28H28V16H34L24 4Z" fill="currentColor" opacity="0.8" />
                            <path d="M8 34V40C8 41.1 8.9 42 10 42H38C39.1 42 40 41.1 40 40V34"
                                stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                        </svg>
                    </div>
                    <p className="upload-text">
                        <strong>Drop PDFs here</strong> or click to browse
                    </p>
                    <span className="upload-hint">Multiple PDFs supported • Max 50MB each</span>
                </div>
            </div>

            {/* File list */}
            {files.length > 0 && (
                <div className="file-list">
                    <div className="file-list-header">
                        <span className="file-list-count">{files.length} file{files.length > 1 ? 's' : ''} selected</span>
                        {!disabled && (
                            <button className="file-list-clear" onClick={(e) => { e.stopPropagation(); onFilesChange([]); }}>
                                Clear all
                            </button>
                        )}
                    </div>
                    <ul className="file-list-items">
                        {files.map((f) => (
                            <li key={f.name} className="file-list-item">
                                <span className="file-list-icon">📄</span>
                                <span className="file-list-name">{f.name}</span>
                                <span className="file-list-size">{formatSize(f.size)}</span>
                                {!disabled && (
                                    <button
                                        className="file-list-remove"
                                        onClick={(e) => removeFile(f.name, e)}
                                        title="Remove"
                                    >×</button>
                                )}
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
}
