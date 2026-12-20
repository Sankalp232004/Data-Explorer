document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('csv-file');
    const fileLabel = document.getElementById('file-label');
    const dropzone = document.getElementById('dropzone');

    if (!fileInput || !fileLabel || !dropzone) {
        return;
    }

    function updateLabel() {
        const file = fileInput.files && fileInput.files[0];
        fileLabel.textContent = file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : 'No file selected';
    }

    fileInput.addEventListener('change', updateLabel);

    ['dragenter', 'dragover'].forEach((evt) => {
        dropzone.addEventListener(evt, (e) => {
            e.preventDefault();
            dropzone.classList.add('dragging');
        });
    });

    ['dragleave', 'drop'].forEach((evt) => {
        dropzone.addEventListener(evt, (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragging');
        });
    });

    dropzone.addEventListener('drop', (e) => {
        if (e.dataTransfer && e.dataTransfer.files.length > 0) {
            fileInput.files = e.dataTransfer.files;
            updateLabel();
        }
    });
});
