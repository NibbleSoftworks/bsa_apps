(function () {
    'use strict';

    var swalPromise = null;

    window.ensureSwalLoaded = function () {
        if (window.Swal) return Promise.resolve(window.Swal);
        if (swalPromise) return swalPromise;
        swalPromise = new Promise(function (resolve) {
            var s = document.createElement('script');
            s.src = 'https://cdn.jsdelivr.net/npm/sweetalert2@11';
            s.async = true;
            s.onload = function () { resolve(window.Swal || null); };
            s.onerror = function () { resolve(null); };
            document.head.appendChild(s);
        });
        return swalPromise;
    };

    window.bsaNotify = function (icon, title, text) {
        return window.ensureSwalLoaded().then(function (SwalLib) {
            if (!SwalLib) {
                alert((title ? title + '\n' : '') + (text || ''));
                return;
            }
            return SwalLib.fire({
                icon: icon || 'info',
                title: title || '',
                text: text || '',
                confirmButtonText: 'OK',
                confirmButtonColor: '#4A342A',
            });
        });
    };

    window.bsaShowLoading = function (title, text) {
        return window.ensureSwalLoaded().then(function (SwalLib) {
            if (!SwalLib) return;
            SwalLib.fire({
                title: title || 'Memproses...',
                text: text || '',
                allowOutsideClick: false,
                allowEscapeKey: false,
                showConfirmButton: false,
                didOpen: function () {
                    SwalLib.showLoading();
                },
            });
        });
    };

    window.bsaConfirmSubmit = function (formEl, opts) {
        if (!formEl || formEl.dataset.bsaConfirmed === '1') return true;
        opts = opts || {};
        window.ensureSwalLoaded().then(function (SwalLib) {
            if (!SwalLib) {
                var msg = (opts.title ? opts.title + '\n' : '') + (opts.text || 'Lanjutkan tindakan ini?');
                if (confirm(msg)) {
                    formEl.dataset.bsaConfirmed = '1';
                    formEl.submit();
                }
                return;
            }
            SwalLib.fire({
                icon: opts.icon || 'question',
                title: opts.title || 'Konfirmasi',
                text: opts.text || '',
                showCancelButton: true,
                confirmButtonText: opts.confirmText || 'Ya, Lanjutkan',
                cancelButtonText: opts.cancelText || 'Batal',
                confirmButtonColor: opts.confirmColor || '#4A342A',
                cancelButtonColor: '#7D5A44',
                reverseButtons: true,
            }).then(function (result) {
                if (result.isConfirmed) {
                    formEl.dataset.bsaConfirmed = '1';
                    formEl.submit();
                }
            });
        });
        return false;
    };

    function runQueued(fn) {
        if (typeof fn !== 'function') return;
        window.ensureSwalLoaded().then(function (SwalLib) {
            try { fn(SwalLib); } catch (e) { console.error(e); }
        });
    }
    var pending = Array.isArray(window.bsaQueue) ? window.bsaQueue : [];
    window.bsaQueue = { push: runQueued };
    pending.forEach(runQueued);

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () { window.ensureSwalLoaded(); });
    } else {
        window.ensureSwalLoaded();
    }
})();
