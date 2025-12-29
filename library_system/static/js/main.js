/**
 * Main JavaScript File
 * Global functionality for the Library Verification System
 */

(function() {
    'use strict';
    
    // Initialize when DOM is ready
    document.addEventListener('DOMContentLoaded', function() {
        initSidebar();
        initTooltips();
        initConfirmDialogs();
        initDataTables();
        initCharts();
        autoHideAlerts();
        fetchNotifications(); // Initial fetch on page load
    });
    
    /**
     * Fetch notifications
     */
    function fetchNotifications() {
        $.ajax({
            url: '/notifications/get_notifications/',
            method: 'GET',
            success: function(data) {
                const count = data.count || 0;
                const notifications = data.notifications || []; // Ensure notifications is an array
                
                $('#notifications-count').text(count);
                
                const notificationsList = $('#notifications-list');
                notificationsList.empty();
                
                if (count === 0) {
                    notificationsList.append('<a class="dropdown-item text-center small text-gray-500">No new notifications</a>');
                } else {
                    notifications.forEach(function(notification) {
                        const notificationItem = $(
                            `<a class="dropdown-item d-flex align-items-center" href="${notification.link || '#'}" data-notification-id="${notification.id}">
                                <div class="mr-3">
                                    <div class="icon-circle bg-primary">
                                        <i class="fas fa-bell text-white"></i>
                                    </div>
                                </div>
                                <div>
                                    <div class="small text-gray-500">${notification.timestamp}</div>
                                    <span class="font-weight-bold">${notification.message}</span>
                                </div>
                            </a>`
                        );
                        notificationsList.append(notificationItem);
                    });
                }
            },
            error: function(error) {
                console.error('Error fetching notifications:', error);
            }
        });
    }

    // Mark notification as read
    $(document).on('click', '#notifications-list .dropdown-item', function(e) {
        const notificationId = $(this).data('notification-id');
        if (notificationId) {
            $.ajax({
                url: '/notifications/mark_as_read/',
                method: 'POST',
                data: {
                    'notification_id': notificationId,
                    'csrfmiddlewaretoken': getCookie('csrftoken')
                },
                success: function(response) {
                    if (response.status === 'success') {
                        fetchNotifications(); // Refresh notifications after marking as read
                    }
                },
                error: function(error) {
                    console.error('Error marking notification as read:', error);
                }
            });
        }
    });

    // Fetch notifications every 30 seconds (adjust as needed)
    setInterval(fetchNotifications, 30000);

    // CSRF token helper for AJAX POST requests
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    
    /**
     * Sidebar Toggle
     */
    function initSidebar() {
        const sidebarToggle = document.getElementById('sidebarToggle');
        const sidebar = document.getElementById('sidebar');
        const body = document.body;

        // Set initial state based on screen size
        if (window.innerWidth > 768) {
            body.classList.remove('sidebar-collapsed'); // Sidebar visible by default on desktop
        } else {
            body.classList.add('sidebar-collapsed'); // Sidebar hidden by default on mobile
        }

        if (sidebarToggle) {
            sidebarToggle.addEventListener('click', function() {
                body.classList.toggle('sidebar-collapsed');
            });
        }

        // Close sidebar on mobile when clicking outside
        document.addEventListener('click', function(e) {
            if (window.innerWidth <= 768 && !body.classList.contains('sidebar-collapsed')) {
                if (!sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
                    body.classList.add('sidebar-collapsed');
                }
            }
        });

        // Handle resize events to adjust sidebar state
        window.addEventListener('resize', function() {
            if (window.innerWidth > 768) {
                body.classList.remove('sidebar-collapsed');
            } else {
                body.classList.add('sidebar-collapsed');
            }
        });
    }
    
    /**
     * Initialize Bootstrap Tooltips
     */
    function initTooltips() {
        const tooltipTriggerList = [].slice.call(
            document.querySelectorAll('[data-bs-toggle="tooltip"]')
        );
        tooltipTriggerList.map(function(tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
    
    /**
     * Confirmation Dialogs
     */
    function initConfirmDialogs() {
        document.querySelectorAll('[data-confirm]').forEach(element => {
            element.addEventListener('click', function(e) {
                const message = this.dataset.confirm || 'Are you sure?';
                if (!confirm(message)) {
                    e.preventDefault();
                    return false;
                }
            });
        });
    }
    
    /**
     * Initialize DataTables
     */
    function initDataTables() {
        if (typeof $.fn.DataTable !== 'undefined') {
            $('.data-table').DataTable({
                responsive: true,
                pageLength: 25,
                order: [[0, 'asc']],
                language: {
                    search: "_INPUT_",
                    searchPlaceholder: "Search..."
                }
            });
        }
    }
    
    /**
     * Initialize Charts
     */
    function initCharts() {
        // Chart.js default configuration
        if (typeof Chart !== 'undefined') {
            Chart.defaults.font.family = "'Inter', sans-serif";
            Chart.defaults.color = '#6b7280';
        }
    }
    
    /**
     * Auto-hide alerts after 5 seconds
     */
    function autoHideAlerts() {
        const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(alert => {
            setTimeout(() => {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }, 5000);
        });
    }
    
    /**
     * AJAX Helper Functions
     */
    window.LibrarySystem = {
        /**
         * Make AJAX request
         */
        ajax: function(url, options = {}) {
            const defaults = {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            };
            
            // Add CSRF token for non-GET requests
            if (options.method && options.method !== 'GET') {
                defaults.headers['X-CSRFToken'] = this.getCsrfToken();
            }
            
            const config = { ...defaults, ...options };
            
            return fetch(url, config)
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .catch(error => {
                    console.error('AJAX Error:', error);
                    throw error;
                });
        },
        
        /**
         * Get CSRF token from cookie
         */
        getCsrfToken: function() {
            const name = 'csrftoken';
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                        break;
                    }
                }
            }
            return cookieValue;
        },
        
        /**
         * Show toast notification
         */
        toast: function(message, type = 'info') {
            const toastContainer = document.querySelector('.messages-container') || 
                                   this.createToastContainer();
            
            const toast = document.createElement('div');
            toast.className = `alert alert-${type} alert-dismissible fade show`;
            toast.setAttribute('role', 'alert');
            
            const icon = this.getToastIcon(type);
            
            toast.innerHTML = `
                <i class="${icon} me-2"></i>
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            `;
            
            toastContainer.appendChild(toast);
            
            setTimeout(() => {
                const bsAlert = new bootstrap.Alert(toast);
                bsAlert.close();
            }, 5000);
        },
        
        /**
         * Create toast container if it doesn't exist
         */
        createToastContainer: function() {
            const container = document.createElement('div');
            container.className = 'messages-container';
            document.body.appendChild(container);
            return container;
        },
        
        /**
         * Get icon for toast type
         */
        getToastIcon: function(type) {
            const icons = {
                'success': 'fas fa-check-circle',
                'error': 'fas fa-exclamation-circle',
                'danger': 'fas fa-exclamation-circle',
                'warning': 'fas fa-exclamation-triangle',
                'info': 'fas fa-info-circle'
            };
            return icons[type] || icons['info'];
        },
        
        /**
         * Show loading overlay
         */
        showLoading: function(message = 'Loading...') {
            const overlay = document.createElement('div');
            overlay.id = 'loadingOverlay';
            overlay.className = 'loading-overlay';
            overlay.innerHTML = `
                <div class="loading-content">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    <p class="mt-3">${message}</p>
                </div>
            `;
            document.body.appendChild(overlay);
        },
        
        /**
         * Hide loading overlay
         */
        hideLoading: function() {
            const overlay = document.getElementById('loadingOverlay');
            if (overlay) {
                overlay.remove();
            }
        },
        
        /**
         * Format date
         */
        formatDate: function(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        },
        
        /**
         * Format datetime
         */
        formatDateTime: function(dateString) {
            const date = new Date(dateString);
            return date.toLocaleString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
        }
    };
    
})();

// Add loading overlay styles
const style = document.createElement('style');
style.textContent = `
    .loading-overlay {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.7);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 99999;
    }
    
    .loading-content {
        background: white;
        padding: 40px;
        border-radius: 15px;
        text-align: center;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
    }
    
    .loading-content .spinner-border {
        width: 3rem;
        height: 3rem;
    }
    
    .loading-content p {
        margin: 0;
        color: #374151;
        font-weight: 600;
    }
`;
document.head.appendChild(style);