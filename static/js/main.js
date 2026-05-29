// Main JavaScript functionality for Uber Analytics Platform

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Loading states for buttons
    const loadingButtons = document.querySelectorAll('.btn-loading');
    loadingButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const originalText = button.innerHTML;
            button.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Loading...';
            button.disabled = true;
            
            // Re-enable after 3 seconds (fallback)
            setTimeout(function() {
                button.innerHTML = originalText;
                button.disabled = false;
            }, 3000);
        });
    });

    // File upload validation
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(function(input) {
        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                // Check file size (max 10MB)
                if (file.size > 10 * 1024 * 1024) {
                    alert('File size must be less than 10MB');
                    this.value = '';
                    return;
                }
                
                // Check file type for CSV uploads
                if (this.accept && this.accept.includes('.csv')) {
                    if (!file.name.toLowerCase().endsWith('.csv')) {
                        alert('Please select a CSV file');
                        this.value = '';
                        return;
                    }
                }
                
                // Show file name
                const fileName = file.name;
                const fileInfo = this.parentNode.querySelector('.file-info');
                if (fileInfo) {
                    fileInfo.textContent = `Selected: ${fileName}`;
                    fileInfo.classList.add('text-success');
                }
            }
        });
    });

    // Smooth scrolling for anchor links
    const anchorLinks = document.querySelectorAll('a[href^="#"]');
    anchorLinks.forEach(function(link) {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Copy to clipboard functionality
    const copyButtons = document.querySelectorAll('.btn-copy');
    copyButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const target = document.querySelector(this.dataset.target);
            if (target) {
                navigator.clipboard.writeText(target.textContent).then(function() {
                    // Show success feedback
                    const originalText = button.innerHTML;
                    button.innerHTML = '<i class="fas fa-check"></i> Copied!';
                    button.classList.add('btn-success');
                    
                    setTimeout(function() {
                        button.innerHTML = originalText;
                        button.classList.remove('btn-success');
                    }, 2000);
                });
            }
        });
    });

    // Dynamic form field updates
    const dependentSelects = document.querySelectorAll('[data-depends-on]');
    dependentSelects.forEach(function(select) {
        const dependsOn = document.getElementById(select.dataset.dependsOn);
        if (dependsOn) {
            dependsOn.addEventListener('change', function() {
                updateDependentField(select, this.value);
            });
        }
    });

    // Chart refresh functionality
    const refreshChartButtons = document.querySelectorAll('.btn-refresh-chart');
    refreshChartButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const chartContainer = button.closest('.card').querySelector('.chart-container');
            if (chartContainer) {
                showChartLoading(chartContainer);
                // Reload the chart (implementation depends on specific chart type)
                setTimeout(function() {
                    hideChartLoading(chartContainer);
                }, 2000);
            }
        });
    });
});

// Utility functions
function showLoading(element) {
    const loadingHtml = `
        <div class="text-center p-4 loading-overlay">
            <div class="spinner-border text-primary" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
            <p class="mt-2">Loading...</p>
        </div>
    `;
    element.innerHTML = loadingHtml;
}

function hideLoading(element) {
    const loadingOverlay = element.querySelector('.loading-overlay');
    if (loadingOverlay) {
        loadingOverlay.remove();
    }
}

function showChartLoading(chartContainer) {
    const loading = document.createElement('div');
    loading.className = 'chart-loading position-absolute top-50 start-50 translate-middle';
    loading.innerHTML = `
        <div class="spinner-border text-primary" role="status">
            <span class="visually-hidden">Loading chart...</span>
        </div>
    `;
    chartContainer.style.position = 'relative';
    chartContainer.appendChild(loading);
}

function hideChartLoading(chartContainer) {
    const loading = chartContainer.querySelector('.chart-loading');
    if (loading) {
        loading.remove();
    }
}

function updateDependentField(field, value) {
    // Implementation for updating dependent form fields
    // This would be customized based on specific field relationships
    console.log(`Updating ${field.name} based on ${value}`);
}

function showToast(message, type = 'info') {
    const toastHtml = `
        <div class="toast align-items-center text-white bg-${type} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    let toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
        document.body.appendChild(toastContainer);
    }
    
    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    const toastElement = toastContainer.lastElementChild;
    const toast = new bootstrap.Toast(toastElement);
    toast.show();
    
    // Remove toast element after it's hidden
    toastElement.addEventListener('hidden.bs.toast', function() {
        toastElement.remove();
    });
}

// Form submission helpers
function validateForm(form) {
    const requiredFields = form.querySelectorAll('[required]');
    let isValid = true;
    
    requiredFields.forEach(function(field) {
        if (!field.value.trim()) {
            field.classList.add('is-invalid');
            isValid = false;
        } else {
            field.classList.remove('is-invalid');
            field.classList.add('is-valid');
        }
    });
    
    return isValid;
}

function resetForm(form) {
    form.reset();
    form.classList.remove('was-validated');
    
    const inputs = form.querySelectorAll('.form-control, .form-select');
    inputs.forEach(function(input) {
        input.classList.remove('is-valid', 'is-invalid');
    });
}

// API helpers
async function makeApiRequest(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API request failed:', error);
        throw error;
    }
}

// Local storage helpers
function saveToLocalStorage(key, data) {
    try {
        localStorage.setItem(key, JSON.stringify(data));
        return true;
    } catch (error) {
        console.error('Failed to save to localStorage:', error);
        return false;
    }
}

function loadFromLocalStorage(key) {
    try {
        const data = localStorage.getItem(key);
        return data ? JSON.parse(data) : null;
    } catch (error) {
        console.error('Failed to load from localStorage:', error);
        return null;
    }
}

// Export functions for use in other scripts
window.UberAnalytics = {
    showLoading,
    hideLoading,
    showToast,
    validateForm,
    resetForm,
    makeApiRequest,
    saveToLocalStorage,
    loadFromLocalStorage
};
