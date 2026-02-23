const API_BASE = 'http://localhost:8001';

/**
 * Extract data from a single PDF using the streaming SSE endpoint.
 */
export async function extractWithProgress(file, onProgress) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE}/api/extract-stream`, {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        throw new Error(`Server error: ${response.status} ${response.statusText}`);
    }

    return consumeSSE(response, (event) => {
        if (event.type === 'progress') onProgress?.(event);
    });
}

/**
 * Extract data from multiple PDFs using the batch SSE endpoint.
 * Files are processed sequentially on the server.
 *
 * @param {File[]} files
 * @param {Function} onProgress  - called with each progress event (includes file_index)
 * @param {Function} onFileStart - called when a new file starts: ({ file_index, file_name, total_files })
 * @param {Function} onFileResult- called when a file completes: ({ file_index, file_name, data })
 * @param {Function} onFileError - called when a file fails: ({ file_index, file_name, message })
 * @returns {Promise<void>}
 */
export async function extractBatchWithProgress(files, {
    onProgress,
    onFileStart,
    onFileResult,
    onFileError,
} = {}) {
    const formData = new FormData();
    for (const f of files) formData.append('files', f);

    const response = await fetch(`${API_BASE}/api/extract-batch-stream`, {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        throw new Error(`Server error: ${response.status} ${response.statusText}`);
    }

    await consumeSSE(response, (event) => {
        switch (event.type) {
            case 'file_start': onFileStart?.(event); break;
            case 'progress': onProgress?.(event); break;
            case 'file_result': onFileResult?.(event); break;
            case 'file_error': onFileError?.(event); break;
            case 'batch_done': break;
            default: break;
        }
    }, /* waitForResult */ false);
}

/**
 * Shared SSE reader. Reads chunks, parses events, fires callback.
 * If waitForResult=true (single-file), returns the result payload.
 */
async function consumeSSE(response, onEvent, waitForResult = true) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let finalResult = null;

    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop();

        for (const line of lines) {
            if (!line.startsWith('data: ')) continue;
            try {
                const event = JSON.parse(line.slice(6));
                if (event.type === 'error') throw new Error(event.message);
                if (event.type === 'result') finalResult = event.data;
                onEvent(event);
            } catch (err) {
                if (err.message && !err.message.startsWith('JSON')) throw err;
            }
        }
    }

    if (waitForResult && !finalResult) throw new Error('No result received from server');
    return finalResult;
}

/**
 * Check backend health
 */
export async function checkHealth() {
    const response = await fetch(`${API_BASE}/health`);
    return response.json();
}
