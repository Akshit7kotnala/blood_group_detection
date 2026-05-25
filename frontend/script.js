const API_BASE_URL = window.location.origin;
const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"];

const state = {
    file: null,
};

const elements = {
    analyzeButton: document.getElementById("analyzeButton"),
    apiStatus: document.getElementById("apiStatus"),
    chooseFileButton: document.getElementById("chooseFileButton"),
    dropZone: document.getElementById("dropZone"),
    fileDimensions: document.getElementById("fileDimensions"),
    fileInput: document.getElementById("fileInput"),
    fileName: document.getElementById("fileName"),
    fileSize: document.getElementById("fileSize"),
    message: document.getElementById("message"),
    modelList: document.getElementById("modelList"),
    modelsLoaded: document.getElementById("modelsLoaded"),
    previewCard: document.getElementById("previewCard"),
    previewImage: document.getElementById("previewImage"),
    resetButton: document.getElementById("resetButton"),
    resultConfidence: document.getElementById("resultConfidence"),
    resultLeadModel: document.getElementById("resultLeadModel"),
    resultMethod: document.getElementById("resultMethod"),
    resultPanel: document.getElementById("resultPanel"),
    resultPrediction: document.getElementById("resultPrediction"),
    resultRequestId: document.getElementById("resultRequestId"),
    resultTime: document.getElementById("resultTime"),
};

document.addEventListener("DOMContentLoaded", () => {
    wireEvents();
    loadSystemStatus();
});

function wireEvents() {
    elements.chooseFileButton.addEventListener("click", () => elements.fileInput.click());
    elements.fileInput.addEventListener("change", onFileChange);
    elements.analyzeButton.addEventListener("click", runPrediction);
    elements.resetButton.addEventListener("click", resetView);

    elements.dropZone.addEventListener("click", () => elements.fileInput.click());
    elements.dropZone.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            elements.fileInput.click();
        }
    });

    ["dragenter", "dragover"].forEach((eventName) => {
        elements.dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            elements.dropZone.classList.add("active");
        });
    });

    ["dragleave", "drop"].forEach((eventName) => {
        elements.dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            elements.dropZone.classList.remove("active");
        });
    });

    elements.dropZone.addEventListener("drop", (event) => {
        const [file] = event.dataTransfer.files;
        if (file) {
            setSelectedFile(file);
        }
    });
}

async function loadSystemStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/status`);
        const data = await response.json();

        elements.apiStatus.textContent = data.status;
        elements.modelsLoaded.textContent = `${data.models_loaded} / ${data.total_models}`;
    } catch (error) {
        elements.apiStatus.textContent = "offline";
        elements.modelsLoaded.textContent = "Unavailable";
        showMessage("Unable to reach the backend API.", "error");
    }
}

function onFileChange(event) {
    const [file] = event.target.files;
    if (file) {
        setSelectedFile(file);
    }
}

function setSelectedFile(file) {
    const validationError = validateFile(file);
    if (validationError) {
        showMessage(validationError, "error");
        return;
    }

    state.file = file;
    elements.analyzeButton.disabled = false;
    renderPreview(file);
    showMessage("Image ready. Click analyze to start prediction.", "success");
}

function validateFile(file) {
    const fileName = file.name.toLowerCase();
    const hasAllowedExtension = ALLOWED_EXTENSIONS.some((extension) => fileName.endsWith(extension));

    if (!file.type.startsWith("image/") && !hasAllowedExtension) {
        return "Please choose a JPG, PNG, BMP, TIF, or TIFF image.";
    }

    if (file.size > MAX_FILE_SIZE) {
        return "Image is larger than 10 MB.";
    }

    return null;
}

function renderPreview(file) {
    const reader = new FileReader();

    reader.onload = (event) => {
        elements.previewImage.src = event.target.result;
        elements.previewCard.classList.remove("hidden");
        elements.fileName.textContent = file.name;
        elements.fileSize.textContent = formatFileSize(file.size);
    };

    elements.previewImage.onload = () => {
        elements.fileDimensions.textContent = `${elements.previewImage.naturalWidth} x ${elements.previewImage.naturalHeight}`;
    };

    reader.readAsDataURL(file);
}

async function runPrediction() {
    if (!state.file) {
        showMessage("Choose an image first.", "error");
        return;
    }

    elements.analyzeButton.disabled = true;
    showMessage("Uploading image and running all models...", "");

    const formData = new FormData();
    formData.append("file", state.file);

    try {
        const response = await fetch(`${API_BASE_URL}/predict`, {
            method: "POST",
            body: formData,
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Prediction failed.");
        }

        renderResults(data);
        showMessage("Prediction completed successfully.", "success");
    } catch (error) {
        showMessage(error.message, "error");
    } finally {
        elements.analyzeButton.disabled = false;
    }
}

function renderResults(data) {
    const { consensus, predictions } = data;

    elements.resultPanel.classList.remove("hidden");
    elements.resultPrediction.textContent = consensus.prediction || "Unavailable";
    elements.resultConfidence.textContent = formatPercent(consensus.confidence || 0);
    elements.resultMethod.textContent = formatLabel(consensus.method || "unknown");
    elements.resultLeadModel.textContent = (consensus.source_model || "none").toUpperCase();
    elements.resultTime.textContent = `${data.processing_time.toFixed(2)} s`;
    elements.resultRequestId.textContent = data.request_id.slice(0, 8);

    elements.modelList.innerHTML = "";

    Object.entries(predictions).forEach(([name, result]) => {
        const card = document.createElement("article");
        const isLeadModel = consensus.source_model === name;

        card.className = `model-card${isLeadModel ? " lead" : ""}`;
        card.innerHTML = `
            <div class="model-main">
                <h4>${name.toUpperCase()}</h4>
                <p>${result.description || "No description available."}</p>
            </div>
            <div class="model-meta">
                <span>${isLeadModel ? "Lead model" : "Prediction"}</span>
                <strong>${result.prediction || "Unavailable"}</strong>
                <span>${formatPercent(result.confidence || 0)} confidence</span>
            </div>
        `;

        elements.modelList.appendChild(card);
    });
}

function resetView() {
    state.file = null;
    elements.fileInput.value = "";
    elements.previewImage.src = "";
    elements.previewCard.classList.add("hidden");
    elements.resultPanel.classList.add("hidden");
    elements.analyzeButton.disabled = true;
    elements.fileName.textContent = "-";
    elements.fileSize.textContent = "-";
    elements.fileDimensions.textContent = "-";
    showMessage("Use JPG, PNG, BMP, TIF, or TIFF files up to 10 MB.", "");
}

function showMessage(text, type) {
    elements.message.textContent = text;
    elements.message.className = "message";
    if (type) {
        elements.message.classList.add(type);
    }
}

function formatPercent(value) {
    return `${(value * 100).toFixed(1)}%`;
}

function formatLabel(value) {
    return value
        .split("_")
        .map((item) => item.charAt(0).toUpperCase() + item.slice(1))
        .join(" ");
}

function formatFileSize(sizeInBytes) {
    if (sizeInBytes < 1024) {
        return `${sizeInBytes} B`;
    }

    if (sizeInBytes < 1024 * 1024) {
        return `${(sizeInBytes / 1024).toFixed(1)} KB`;
    }

    return `${(sizeInBytes / (1024 * 1024)).toFixed(1)} MB`;
}
