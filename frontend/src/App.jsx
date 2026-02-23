import { useState, useCallback, useEffect } from 'react';
import FileUpload from './components/FileUpload';
import ProgressSteps from './components/ProgressSteps';
import ProcessingMetrics from './components/ProcessingMetrics';
import ComplianceReport from './components/ComplianceReport';
import { extractWithProgress, extractBatchWithProgress } from './api';

const STAGES = [
  { id: 'pdf_detection', label: 'PDF Detection', icon: '📄' },
  { id: 'text_extraction', label: 'Text Extraction', icon: '📝' },
  { id: 'ai_processing', label: 'AI Processing', icon: '🤖' },
  { id: 'structuring', label: 'Result Structuring', icon: '🏗️' },
  { id: 'output_ready', label: 'Output Ready', icon: '✅' },
];

const INITIAL_FILE_STATE = {
  stage: null,
  progress: 0,
  completedStages: [],
  result: null,
  error: null,
  status: 'idle', // idle | processing | done | error
};

function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light');
  const [appState, setAppState] = useState('idle'); // idle | processing | done | error
  const [files, setFiles] = useState([]);
  const [fileStates, setFileStates] = useState({}); // keyed by filename
  const [activeFileIndex, setActiveFileIndex] = useState(0);
  const [batchInfo, setBatchInfo] = useState(null); // { currentIndex, total }
  const [globalError, setGlobalError] = useState(null);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme(prev => prev === 'light' ? 'dark' : 'light');
  }, []);

  const handleFilesChange = useCallback((newFiles) => {
    setFiles(newFiles);
    setGlobalError(null);
    setAppState('idle');
    setFileStates({});
    setBatchInfo(null);
    setActiveFileIndex(0);
  }, []);

  const updateFileState = useCallback((fileName, patch) => {
    setFileStates(prev => ({
      ...prev,
      [fileName]: { ...(prev[fileName] || INITIAL_FILE_STATE), ...patch }
    }));
  }, []);

  const handleExtract = useCallback(async () => {
    if (!files.length) return;

    // Initialize all file states
    const initStates = {};
    for (const f of files) initStates[f.name] = { ...INITIAL_FILE_STATE };
    setFileStates(initStates);
    setGlobalError(null);
    setAppState('processing');
    setActiveFileIndex(0);
    setBatchInfo(files.length > 1 ? { currentIndex: 0, total: files.length } : null);

    try {
      if (files.length === 1) {
        // ── Single file: use the original /extract-stream endpoint ──
        const file = files[0];
        updateFileState(file.name, { status: 'processing' });

        const result = await extractWithProgress(file, (event) => {
          const stageIndex = STAGES.findIndex(s => s.id === event.stage);
          updateFileState(file.name, {
            stage: event.stage,
            progress: event.progress,
            completedStages: stageIndex > 0 ? STAGES.slice(0, stageIndex).map(s => s.id) : [],
          });
          if (event.stage === 'output_ready') {
            updateFileState(file.name, { completedStages: STAGES.map(s => s.id) });
          }
        });

        updateFileState(file.name, { result, status: 'done', progress: 100 });
      } else {
        // ── Multiple files: use /extract-batch-stream ──
        await extractBatchWithProgress(files, {
          onFileStart: ({ file_index, file_name, total_files }) => {
            setActiveFileIndex(file_index);
            setBatchInfo({ currentIndex: file_index, total: total_files });
            updateFileState(file_name, { status: 'processing' });
          },
          onProgress: ({ file_name, stage, progress: prog }) => {
            const stageIndex = STAGES.findIndex(s => s.id === stage);
            updateFileState(file_name, {
              stage,
              progress: prog,
              completedStages: stageIndex > 0 ? STAGES.slice(0, stageIndex).map(s => s.id) : [],
            });
            if (stage === 'output_ready') {
              updateFileState(file_name, { completedStages: STAGES.map(s => s.id) });
            }
          },
          onFileResult: ({ file_name, data }) => {
            updateFileState(file_name, { result: data, status: 'done', progress: 100 });
          },
          onFileError: ({ file_name, message }) => {
            updateFileState(file_name, { error: message, status: 'error' });
          },
        });
      }

      setAppState('done');
      setBatchInfo(null);
    } catch (err) {
      setGlobalError(err.message || 'Extraction failed. Please try again.');
      setAppState('error');
      setBatchInfo(null);
    }
  }, [files, updateFileState]);

  const handleReset = useCallback(() => {
    setFiles([]);
    setFileStates({});
    setAppState('idle');
    setGlobalError(null);
    setBatchInfo(null);
    setActiveFileIndex(0);
  }, []);

  const isProcessing = appState === 'processing';
  const isDone = appState === 'done';

  // The file whose progress we show in the ProgressSteps panel
  const activeFile = files[activeFileIndex];
  const activeState = activeFile ? (fileStates[activeFile.name] || INITIAL_FILE_STATE) : INITIAL_FILE_STATE;

  // Completed results for displaying
  const doneFiles = files.filter(f => fileStates[f.name]?.status === 'done');

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <button className="logo-home-btn" onClick={handleReset} title="Go to home">
            <div className="logo">
              <span className="logo-icon">⚡</span>
              <h1>PDF Data Extractor</h1>
            </div>
            <p className="subtitle">AI-powered document analysis &amp; structured data extraction</p>
          </button>
        </div>
        <button className="theme-toggle" onClick={toggleTheme} title="Toggle theme">
          {theme === 'light' ? '🌙' : '☀️'}
        </button>
      </header>

      <main className="app-main">
        {/* Upload Section */}
        <section className="upload-section">
          <FileUpload
            onFilesChange={handleFilesChange}
            files={files}
            disabled={isProcessing}
          />

          {files.length > 0 && !isProcessing && !isDone && (
            <button className="extract-btn" onClick={handleExtract}>
              <span className="btn-icon">🚀</span>
              Extract {files.length > 1 ? `${files.length} PDFs` : 'Data'}
            </button>
          )}

          {isDone && (
            <button className="reset-btn reset-btn--subtle" onClick={handleReset}>
              <span className="btn-icon">↻</span>
              Extract Another
            </button>
          )}
        </section>

        {/* Global Error */}
        {globalError && (
          <div className="error-card">
            <span className="error-icon">⚠️</span>
            <div>
              <strong>Extraction Failed</strong>
              <p>{globalError}</p>
            </div>
          </div>
        )}

        {/* Batch counter badge */}
        {isProcessing && batchInfo && (
          <div className="batch-counter">
            <span className="batch-counter-icon">📂</span>
            Processing file <strong>{batchInfo.currentIndex + 1}</strong> of <strong>{batchInfo.total}</strong>
            {activeFile && <span className="batch-filename"> — {activeFile.name}</span>}
          </div>
        )}

        {/* Progress Section — shows active file */}
        {isProcessing && (
          <section className="progress-section">
            <ProgressSteps
              stages={STAGES}
              currentStage={activeState.stage}
              completedStages={activeState.completedStages}
              progress={activeState.progress}
            />
          </section>
        )}

        {/* Results Section — one panel per completed file */}
        {isDone && doneFiles.length > 0 && (
          <section className="results-section">
            {doneFiles.map((f) => {
              const fs = fileStates[f.name];
              return (
                <div key={f.name} className="result-file-block">
                  {files.length > 1 && (
                    <div className="result-file-header">
                      <span className="result-file-icon">📄</span>
                      <span className="result-file-name">{f.name}</span>
                    </div>
                  )}
                  {fs.result && (
                    <>
                      <ProcessingMetrics result={fs.result} />
                      <ComplianceReport result={fs.result} />
                    </>
                  )}
                  {fs.error && (
                    <div className="error-card">
                      <span className="error-icon">⚠️</span>
                      <div>
                        <strong>Failed</strong>
                        <p>{fs.error}</p>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </section>
        )}
      </main>

      <footer className="app-footer">
        <p>Powered by Groq • Universal Document Processing</p>
      </footer>
    </div>
  );
}

export default App;
