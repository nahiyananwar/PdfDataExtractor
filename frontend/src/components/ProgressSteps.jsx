export default function ProgressSteps({ stages, currentStage, completedStages, progress }) {
    return (
        <div className="progress-steps">
            <div className="progress-header">
                <h3>Processing Document</h3>
                <span className="progress-percent">{progress}%</span>
            </div>

            <div className="progress-bar-track">
                <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
            </div>

            <div className="steps-list">
                {stages.map((stage, index) => {
                    const isCompleted = completedStages.includes(stage.id);
                    const isCurrent = currentStage === stage.id && !isCompleted;

                    let status = 'pending';
                    if (isCompleted) status = 'completed';
                    else if (isCurrent) status = 'active';

                    return (
                        <div key={stage.id} className={`step-item step-${status}`}>
                            <div className="step-indicator">
                                {isCompleted ? (
                                    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                                        <path d="M3 8L6.5 11.5L13 4.5" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
                                    </svg>
                                ) : isCurrent ? (
                                    <div className="step-spinner" />
                                ) : (
                                    <span className="step-number">{index + 1}</span>
                                )}
                            </div>
                            <div className="step-content">
                                <span className="step-icon">{stage.icon}</span>
                                <span className="step-label">{stage.label}</span>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
