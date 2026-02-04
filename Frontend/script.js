// Configuration
const API_URL = 'http://127.0.0.1:5000/api';

// DOM Elements
const uploadZone = document.getElementById('uploadZone');
const fileInput = document.getElementById('fileInput');
const previewContainer = document.getElementById('previewContainer');
const imagePreview = document.getElementById('imagePreview');
const uploadSection = document.getElementById('uploadSection');
const loadingSection = document.getElementById('loadingSection');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');

// Buttons
const analyzeBtn = document.getElementById('analyzeBtn');
const changeImageBtn = document.getElementById('changeImageBtn');
const newSearchBtn = document.getElementById('newSearchBtn');
const retryBtn = document.getElementById('retryBtn');

// State
let selectedFile = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    addSVGGradient();
});

function setupEventListeners() {
    // Upload zone click
    uploadZone.addEventListener('click', () => fileInput.click());
    
    // File input change
    fileInput.addEventListener('change', handleFileSelect);
    
    // Drag and drop
    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.style.borderColor = 'var(--primary)';
    });
    
    uploadZone.addEventListener('dragleave', () => {
        uploadZone.style.borderColor = 'var(--border)';
    });
    
    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.style.borderColor = 'var(--border)';
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });
    
    // Button clicks - Use event delegation for analyze button since it might not exist yet
    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', () => {
            console.log('Analyze button clicked!');
            analyzeImage();
        });
    }
    
    if (changeImageBtn) {
        changeImageBtn.addEventListener('click', resetUpload);
    }
    
    if (newSearchBtn) {
        newSearchBtn.addEventListener('click', resetUpload);
    }
    
    if (retryBtn) {
        retryBtn.addEventListener('click', resetUpload);
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    handleFile(file);
}

function handleFile(file) {
    // Validate file type
    const validTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/gif', 'image/webp'];
    if (!validTypes.includes(file.type)) {
        showError('Invalid file type. Please upload a PNG, JPG, GIF, or WEBP image.');
        return;
    }
    
    // Validate file size (10MB)
    if (file.size > 10 * 1024 * 1024) {
        showError('File too large. Maximum size is 10MB.');
        return;
    }
    
    selectedFile = file;
    
    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        imagePreview.src = e.target.result;
        uploadZone.parentElement.style.display = 'none';
        previewContainer.style.display = 'block';
    };
    reader.readAsDataURL(file);
}

async function analyzeImage() {
    if (!selectedFile) {
        showError('Please select an image first.');
        return;
    }
    
    // Show loading
    showLoading();
    
    // Prepare form data
    const formData = new FormData();
    formData.append('image', selectedFile);
    
    try {
        // Simulate progress updates
        updateProgress(0, 'Uploading image...');
        
        setTimeout(() => updateProgress(20, 'Detecting faces...'), 500);
        setTimeout(() => updateProgress(40, 'Performing reverse image search...'), 1500);
        setTimeout(() => updateProgress(60, 'Scraping web sources...'), 3000);
        setTimeout(() => updateProgress(80, 'Analyzing with AI...'), 5000);
        
        // Make API request
        const response = await fetch(`${API_URL}/search`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Search failed');
        }
        
        const data = await response.json();
        
        updateProgress(100, 'Complete!');
        
        // Show results after brief delay
        setTimeout(() => displayResults(data), 500);
        
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred while analyzing the image.');
    }
}

function showLoading() {
    previewContainer.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';
    loadingSection.style.display = 'block';
}

function updateProgress(percentage, step) {
    const progressBar = document.getElementById('progressBar');
    const loadingStep = document.getElementById('loadingStep');
    
    progressBar.style.width = `${percentage}%`;
    loadingStep.textContent = step;
}

function displayResults(data) {
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'block';
    
    // Face detection
    document.getElementById('faceCountBadge').textContent = 
        `${data.face_detection.faces_found} face${data.face_detection.faces_found !== 1 ? 's' : ''}`;
    document.getElementById('detectedFace').src = data.face_detection.face_image;
    
    if (data.face_detection.image_with_boxes) {
        document.getElementById('originalWithBoxes').src = data.face_detection.image_with_boxes;
    }
    
    // Confidence score
    displayConfidence(data.confidence);
    
    // AI Analysis
    displayAnalysis(data.analysis);
    
    // Key facts
    if (data.key_facts && data.key_facts.length > 0) {
        displayKeyFacts(data.key_facts);
    }
    
    // Sources
    displaySources(data.sources);
    
    // Update sources count
    document.getElementById('sourcesCount').textContent = `${data.sources_scraped} sources`;
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function displayConfidence(confidence) {
    const scoreElement = document.getElementById('confidenceScore');
    const levelElement = document.getElementById('confidenceLevel');
    const circleElement = document.getElementById('confidenceCircle');
    const factorsElement = document.getElementById('confidenceFactors');
    
    // Animate score
    animateNumber(scoreElement, 0, confidence.score, 1500);
    
    // Set level
    levelElement.textContent = confidence.level;
    levelElement.style.color = getConfidenceColor(confidence.level);
    
    // Animate circle
    const circumference = 2 * Math.PI * 54;
    const offset = circumference - (confidence.score / 100) * circumference;
    circleElement.style.strokeDashoffset = offset;
    
    // Display factors
    if (confidence.factors && confidence.factors.length > 0) {
        factorsElement.innerHTML = '<ul class="confidence-factors">' +
            confidence.factors.map(factor => `<li>${factor}</li>`).join('') +
            '</ul>';
    }
}

function getConfidenceColor(level) {
    switch (level.toLowerCase()) {
        case 'high': return 'var(--success)';
        case 'medium': return 'var(--warning)';
        case 'low': return 'var(--error)';
        default: return 'var(--text-secondary)';
    }
}

function displayAnalysis(analysis) {
    const analysisContent = document.getElementById('analysisContent');
    analysisContent.innerHTML = `<p class="analysis-text">${formatAnalysis(analysis)}</p>`;
}

function formatAnalysis(text) {
    // Simple formatting for better readability
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n\n/g, '</p><p class="analysis-text">')
        .replace(/\n/g, '<br>');
}

function displayKeyFacts(facts) {
    const keyFactsCard = document.getElementById('keyFactsCard');
    const factsList = document.getElementById('factsList');
    
    if (facts.length > 0) {
        keyFactsCard.style.display = 'block';
        factsList.innerHTML = facts.map(fact => `<li>${fact}</li>`).join('');
    }
}

function displaySources(sources) {
    const sourcesList = document.getElementById('sourcesList');
    
    sourcesList.innerHTML = sources.map(source => `
        <div class="source-item">
            <div class="source-icon">${getSourceIcon(source.domain)}</div>
            <div class="source-content">
                <div class="source-title">${escapeHtml(source.title || 'Untitled')}</div>
                <a href="${escapeHtml(source.url)}" target="_blank" rel="noopener noreferrer" class="source-url">
                    ${escapeHtml(source.domain || source.url)}
                </a>
            </div>
            <span class="source-status ${source.success ? 'success' : 'failed'}">
                ${source.success ? 'Scraped' : 'Failed'}
            </span>
        </div>
    `).join('');
}

function getSourceIcon(domain) {
    if (!domain) return '🌐';
    if (domain.includes('wikipedia')) return '📚';
    if (domain.includes('linkedin')) return '💼';
    if (domain.includes('twitter') || domain.includes('x.com')) return '🐦';
    if (domain.includes('facebook')) return '👥';
    if (domain.includes('instagram')) return '📷';
    if (domain.includes('news') || domain.includes('bbc') || domain.includes('cnn')) return '📰';
    return '🌐';
}

function showError(message) {
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    previewContainer.style.display = 'none';
    errorSection.style.display = 'block';
    
    document.getElementById('errorMessage').textContent = message;
}

function resetUpload() {
    selectedFile = null;
    fileInput.value = '';
    
    uploadSection.querySelector('.upload-zone').parentElement.style.display = 'block';
    previewContainer.style.display = 'none';
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Utility Functions
function animateNumber(element, start, end, duration) {
    const startTime = performance.now();
    
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const value = Math.floor(start + (end - start) * easeOutQuart(progress));
        element.textContent = value;
        
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    
    requestAnimationFrame(update);
}

function easeOutQuart(x) {
    return 1 - Math.pow(1 - x, 4);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function addSVGGradient() {
    // Add SVG gradient for confidence circle
    const svg = document.querySelector('.confidence-svg');
    if (svg) {
        const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        const gradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
        gradient.setAttribute('id', 'confidenceGradient');
        gradient.setAttribute('x1', '0%');
        gradient.setAttribute('y1', '0%');
        gradient.setAttribute('x2', '100%');
        gradient.setAttribute('y2', '100%');
        
        const stop1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop1.setAttribute('offset', '0%');
        stop1.setAttribute('stop-color', '#00F5FF');
        
        const stop2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop2.setAttribute('offset', '100%');
        stop2.setAttribute('stop-color', '#FF006E');
        
        gradient.appendChild(stop1);
        gradient.appendChild(stop2);
        defs.appendChild(gradient);
        svg.insertBefore(defs, svg.firstChild);
    }
}

// Check API health on load
async function checkAPIHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        const data = await response.json();
        console.log('API Health:', data);
        
        if (!data.services.gemini || !data.services.serpapi) {
            console.warn('Some services are not configured properly');
        }
    } catch (error) {
        console.error('Could not connect to API:', error);
    }
}

checkAPIHealth();