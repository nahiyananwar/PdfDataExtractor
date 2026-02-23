export default function ProcessingMetrics({ result }) {
    const data = result?.data || result;
    const processingTime = data?.processing_time_ms;
    const stageTimings = data?.stage_timings;
    const docType = data?.document_type;

    const formatTime = (ms) => {
        if (!ms && ms !== 0) return '—';
        if (ms < 1000) return `${ms}ms`;
        return `${(ms / 1000).toFixed(2)}s`;
    };

    return (
        <div className="processing-metrics">
            <div className="metrics-row">
                {processingTime !== undefined && (
                    <div className="metric-badge primary">
                        <span className="metric-icon">⏱️</span>
                        <div>
                            <span className="metric-label">Total Time</span>
                            <span className="metric-value">{formatTime(processingTime)}</span>
                        </div>
                    </div>
                )}

                {docType && (
                    <div className="metric-badge">
                        <span className="metric-icon">📋</span>
                        <div>
                            <span className="metric-label">Document Type</span>
                            <span className="metric-value">{docType}</span>
                        </div>
                    </div>
                )}


            </div>

            {stageTimings && Object.keys(stageTimings).length > 0 && (
                <div className="stage-timings">
                    <span className="timings-label">Stage Breakdown:</span>
                    <div className="timings-pills">
                        {Object.entries(stageTimings).map(([stage, ms]) => (
                            <span key={stage} className="timing-pill">
                                {stage.replace(/_ms$/, '').replace(/_/g, ' ')} — {formatTime(ms)}
                            </span>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
