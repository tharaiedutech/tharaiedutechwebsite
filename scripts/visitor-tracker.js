// THARAI EduTech — anonymous visitor counter.
// Sends one ping per page load to /api/visits with a random id kept in this
// browser's localStorage, so the admin dashboard can show unique visitors.
// No cookies, IP addresses or personal details are collected.
(function () {
    var host = window.location.hostname;
    var apiBase = (typeof API_BASE !== 'undefined') ? API_BASE
        : (host === 'localhost' || host === '127.0.0.1') ? 'http://localhost:5001/api' : '/api';

    function newId() {
        if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
            var r = Math.random() * 16 | 0;
            return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
        });
    }

    var KEY = 'tharai_visitor_id';
    var visitorId;
    try {
        visitorId = localStorage.getItem(KEY);
        if (!visitorId) {
            visitorId = newId();
            localStorage.setItem(KEY, visitorId);
        }
    } catch (e) {
        visitorId = newId(); // storage blocked (private mode): count this load only
    }

    try {
        fetch(apiBase + '/visits', {
            method: 'POST',
            credentials: 'include',
            keepalive: true,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ visitor_id: visitorId, path: window.location.pathname || '/' })
        }).catch(function () { /* never break the page over analytics */ });
    } catch (e) { /* ignore */ }
})();
