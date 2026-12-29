(function () {
    window.filterRoomOptions = function() {
        var sel = document.getElementById('book_ruangan_id');
        var tipeFilter = document.getElementById('filter_room_tipe');
        var lantaiFilter = document.getElementById('filter_room_lantai');
        if (!sel || !tipeFilter || !lantaiFilter) return;

        var wantTipe = tipeFilter.value || 'all';
        var wantLantai = lantaiFilter.value || 'all';
        var selectedInvalid = false;

        sel.querySelectorAll('optgroup').forEach(function(og) {
            var visibleInGroup = 0;
            og.querySelectorAll('option').forEach(function(opt) {
                var oTipe = opt.getAttribute('data-tipe') || '';
                var oLantai = opt.getAttribute('data-lantai') || '';
                var match = (wantTipe === 'all' || oTipe === wantTipe) && (wantLantai === 'all' || oLantai === wantLantai);
                opt.hidden = !match;
                opt.disabled = !match;
                if (match) visibleInGroup++;
                else if (opt.selected) selectedInvalid = true;
            });
            og.hidden = (visibleInGroup === 0);
        });

        if (selectedInvalid) {
            sel.value = '';
            sel.dispatchEvent(new Event('change'));
        }
    };

    (function initFloorFilter() {
        var sel = document.getElementById('book_ruangan_id');
        var lantaiFilter = document.getElementById('filter_room_lantai');
        if (!sel || !lantaiFilter) return;
        var floors = [];
        sel.querySelectorAll('option[data-lantai]').forEach(function(opt) {
            var fl = opt.getAttribute('data-lantai');
            if (fl && floors.indexOf(fl) === -1) floors.push(fl);
        });
        floors.sort(function(a, b) { return parseInt(a, 10) - parseInt(b, 10); });
        floors.forEach(function(fl) {
            var o = document.createElement('option');
            o.value = fl;
            o.textContent = 'Lantai ' + fl;
            lantaiFilter.appendChild(o);
        });
    })();

    window.toggleMisaInputs = function(checked) {
        var box = document.getElementById('misa_inputs_box');
        var wMisa = document.getElementById('input_waktu_misa');
        var nPastor = document.getElementById('input_nama_pastor');
        var tMisa = document.getElementById('input_tempat_misa');
        if (box) box.style.display = checked ? 'flex' : 'none';
        if (wMisa) wMisa.required = !!checked;
        if (nPastor) nPastor.required = !!checked;
        if (tMisa) tMisa.required = !!checked;
    };

    window.toggleSarprasQty = function(cb) {
        if (!cb) return;
        var facId = cb.getAttribute('data-fac-id');
        var inp = document.getElementById('input_fasilitas_qty_' + facId);
        if (inp) {
            inp.disabled = !cb.checked;
            inp.style.display = cb.checked ? 'inline-block' : 'none';
            inp.value = cb.checked ? (parseInt(inp.value || '0', 10) > 0 ? inp.value : '1') : '0';
        }
    };

    window.toggleKateringHint = function(checked) {
        var box = document.getElementById('katering_hint_box');
        var tKon = document.getElementById('input_tempat_konsumsi');
        var cKon = document.getElementById('input_catatan_konsumsi');
        if (box) box.style.display = checked ? 'block' : 'none';
        if (tKon) tKon.required = !!checked;
        if (cKon) cKon.required = !!checked;
    };

    window.togglePastoralDocs = function(isPastoral) {
        var box = document.getElementById('docs_upload_box');
        if (box) box.style.display = isPastoral ? 'none' : 'flex';
    };

    window.toggleHunianExtraBox = function(checked) {
        var box = document.getElementById('hunian_extra_box');
        if (box) box.style.display = checked ? 'block' : 'none';
    };

    function bindHunianCapacityLimits(selectEl, kamarInput, penghuniInput) {
        if (!selectEl || !kamarInput || !penghuniInput) return;
        var syncLimits = function(showAlert) {
            var opt = selectEl.options[selectEl.selectedIndex];
            if (!opt || !opt.value) {
                kamarInput.removeAttribute('max');
                penghuniInput.removeAttribute('max');
                return;
            }
            var maxKamar = parseInt(opt.getAttribute('data-max-kamar') || opt.getAttribute('data-maxunit') || '0', 10);
            var kapPerKamar = parseInt(opt.getAttribute('data-kap-per-kamar') || opt.getAttribute('data-kapasitas') || '2', 10);
            if (maxKamar > 0) {
                kamarInput.max = String(maxKamar);
                var curKamar = parseInt(kamarInput.value || '1', 10);
                if (curKamar > maxKamar) {
                    kamarInput.value = String(maxKamar);
                    curKamar = maxKamar;
                    if (showAlert && window.bsaNotify) {
                        window.bsaNotify('warning', 'Melebihi Jumlah Kamar', 'Jumlah kamar maksimal untuk tipe hunian ini adalah ' + maxKamar + ' kamar.');
                    }
                }
                var maxPenghuni = Math.max(1, (curKamar > 0 ? curKamar : 1)) * (kapPerKamar > 0 ? kapPerKamar : 2);
                penghuniInput.max = String(maxPenghuni);
                var curPenghuni = parseInt(penghuniInput.value || '1', 10);
                if (curPenghuni > maxPenghuni) {
                    penghuniInput.value = String(maxPenghuni);
                    if (showAlert && window.bsaNotify) {
                        window.bsaNotify('warning', 'Melebihi Kapasitas Penghuni', 'Kapasitas maksimal untuk ' + curKamar + ' kamar ini adalah ' + maxPenghuni + ' penghuni (' + kapPerKamar + ' orang/kamar).');
                    }
                }
            }
        };
        selectEl.addEventListener('change', function() { syncLimits(false); });
        kamarInput.addEventListener('change', function() { syncLimits(true); });
        kamarInput.addEventListener('input', function() { syncLimits(false); });
        penghuniInput.addEventListener('change', function() { syncLimits(true); });
        syncLimits(false);
    }

    window.addExtraHunianRow = function() {
        var container = document.getElementById('extra_hunian_rows_container');
        var mainSel = document.getElementById('select_hunian_ruangan_main');
        if (!container || !mainSel) return;

        var mainCi = document.getElementById('input_hunian_checkin');
        var mainCo = document.getElementById('input_hunian_checkout');
        var ciVal = mainCi ? mainCi.value : '';
        var coVal = mainCo ? mainCo.value : '';
        var minVal = mainCi ? (mainCi.min || '') : '';

        var row = document.createElement('div');
        row.className = 'p-3 rounded-3 border extra-hunian-row';
        row.style.backgroundColor = '#FFFFFF';
        row.style.borderColor = '#D7C9B8';
        row.innerHTML =
            '<div class="d-flex justify-content-between align-items-center mb-2">' +
                '<span class="small fw-semibold bsa-text-espresso">Kamar Hunian Tambahan</span>' +
                '<button type="button" class="btn btn-sm bsa-btn-reject py-0 px-2" style="font-size:0.75rem;" onclick="this.closest(\'.extra-hunian-row\').remove()">Hapus</button>' +
            '</div>' +
            '<div class="row g-2">' +
                '<div class="col-12 col-md-4">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Tipe Kamar Hunian <span class="text-danger">*</span></label>' +
                    '<select name="extra_hunian_ruangan_id" class="form-select bsa-input" style="padding-right: 2.25rem !important;" required="required">' + mainSel.innerHTML + '</select>' +
                '</div>' +
                '<div class="col-6 col-md-2">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Jumlah Kamar</label>' +
                    '<input type="number" name="extra_hunian_jumlah_kamar" class="form-control bsa-input" value="1" min="1"/>' +
                '</div>' +
                '<div class="col-6 col-md-2">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Penghuni</label>' +
                    '<input type="number" name="extra_hunian_jumlah_penghuni" class="form-control bsa-input" value="1" min="1"/>' +
                '</div>' +
                '<div class="col-12 col-md-2">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Check-In <span class="text-danger">*</span></label>' +
                    '<input type="datetime-local" name="extra_hunian_checkin" step="300" class="form-control bsa-input" value="' + ciVal + '" min="' + minVal + '" required="required"/>' +
                '</div>' +
                '<div class="col-12 col-md-2">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Check-Out <span class="text-danger">*</span></label>' +
                    '<input type="datetime-local" name="extra_hunian_checkout" step="300" class="form-control bsa-input" value="' + coVal + '" min="' + (ciVal || minVal) + '" required="required"/>' +
                '</div>' +
            '</div>';
        container.appendChild(row);
        var sel = row.querySelector('select[name="extra_hunian_ruangan_id"]');
        var kamarInp = row.querySelector('input[name="extra_hunian_jumlah_kamar"]');
        var pengInp = row.querySelector('input[name="extra_hunian_jumlah_penghuni"]');
        if (sel) sel.selectedIndex = 0;
        bindHunianCapacityLimits(sel, kamarInp, pengInp);
        var ci = row.querySelector('input[name="extra_hunian_checkin"]');
        var co = row.querySelector('input[name="extra_hunian_checkout"]');
        if (ci && co) {
            ci.addEventListener('change', function() {
                if (ci.value) {
                    co.min = ci.value;
                    if (co.value && co.value <= ci.value) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu check-out kamar hunian harus lebih besar daripada waktu check-in.');
                        co.value = '';
                    }
                }
            });
            co.addEventListener('change', function() {
                if (ci.value && co.value && co.value <= ci.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu check-out kamar hunian harus lebih besar daripada waktu check-in.');
                    co.value = '';
                }
            });
        }
    };

    window.toggleLingkupLain = function(val) {
        var inp = document.getElementById('input_lingkup_lain');
        if (inp) inp.style.display = (val === 'Yang lain') ? 'block' : 'none';
    };

    window.toggleJenisLain = function(checked) {
        var inp = document.getElementById('input_jenis_lain');
        if (inp) inp.style.display = checked ? 'block' : 'none';
    };

    window.toggleGladiInputs = function(checked) {
        var box = document.getElementById('gladi_inputs_box');
        if (box) box.style.display = checked ? 'flex' : 'none';
    };

    window.toggleSarprasLain = function(checked) {
        var inp = document.getElementById('input_sarpras_lain');
        if (inp) inp.style.display = checked ? 'block' : 'none';
    };

    var extraBookingCount = 1;
    window.addExtraBookingItem = function() {
        var container = document.getElementById('extra_bookings_container');
        var mainRoomSel = document.getElementById('book_ruangan_id');
        if (!container || !mainRoomSel) return;

        extraBookingCount += 1;
        var roomOptionsHtml = mainRoomSel.innerHTML;
        var mainStart = document.getElementById('book_tanggal_mulai') ? document.getElementById('book_tanggal_mulai').value : '';
        var mainEnd = document.getElementById('book_tanggal_selesai') ? document.getElementById('book_tanggal_selesai').value : '';
        var mainName = document.getElementById('main_booking_name') ? document.getElementById('main_booking_name').value : '';

        var card = document.createElement('div');
        card.className = 'bsa-subpanel py-2 extra-booking-card';
        card.innerHTML = '<div class="d-flex justify-content-between align-items-center mb-2">' +
            '<strong class="small bsa-text-espresso">Peminjaman Tambahan #' + extraBookingCount + '</strong>' +
            '<button type="button" class="btn btn-sm bsa-btn-reject" onclick="this.closest(\'.extra-booking-card\').remove()">Hapus</button>' +
            '</div>' +
            '<div class="row g-2">' +
                '<div class="col-12 col-lg-4">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Pilih Ruangan <span class="text-danger">*</span></label>' +
                    '<select name="extra_ruangan_id" class="form-select bsa-input" required="required">' + roomOptionsHtml + '</select>' +
                '</div>' +
                '<div class="col-12 col-md-8 col-lg-5">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Nama Acara / Keperluan</label>' +
                    '<input type="text" name="extra_name" class="form-control bsa-input" value="' + mainName.replace(/"/g, '&quot;') + '" placeholder="Opsional: sama dengan kegiatan utama"/>' +
                '</div>' +
                '<div class="col-12 col-md-4 col-lg-3">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Jumlah Peserta</label>' +
                    '<input type="number" name="extra_jumlah_peserta" class="form-control bsa-input" value="1" min="1"/>' +
                '</div>' +
                '<div class="col-12 col-md-4">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Waktu Mulai <span class="text-danger">*</span></label>' +
                    '<input type="datetime-local" name="extra_tanggal_mulai" step="300" class="form-control bsa-input" value="' + mainStart + '" required="required"/>' +
                '</div>' +
                '<div class="col-12 col-md-4">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Waktu Selesai <span class="text-danger">*</span></label>' +
                    '<input type="datetime-local" name="extra_tanggal_selesai" step="300" class="form-control bsa-input" value="' + mainEnd + '" required="required"/>' +
                '</div>' +
                '<div class="col-12 col-md-4">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Layout Kursi (Pertemuan)</label>' +
                    '<select name="extra_layout_ruangan" class="form-select bsa-input">' +
                        '<option value="">-- Pilih Layout --</option>' +
                        '<option value="layout_1">Classroom</option>' +
                        '<option value="layout_2">U-Shape</option>' +
                        '<option value="layout_3">Theater</option>' +
                        '<option value="layout_4">Round Table</option>' +
                    '</select>' +
                '</div>' +
                '<div class="col-12 col-md-3">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Jumlah Unit / Kamar</label>' +
                    '<input type="number" name="extra_jumlah_unit" class="form-control bsa-input" value="1" min="1"/>' +
                '</div>' +
                '<div class="col-12 col-md-9">' +
                    '<label class="form-label fw-semibold small bsa-text-espresso">Catatan Tambahan Ruangan Ini</label>' +
                    '<input type="text" name="extra_alasan" class="form-control bsa-input" placeholder="Keperluan khusus untuk ruangan tambahan ini..."/>' +
                '</div>' +
            '</div>';
        container.appendChild(card);
        var extraSel = card.querySelector('select[name="extra_ruangan_id"]');
        if (extraSel) extraSel.selectedIndex = 0;
    };

    function initBookingForm() {
        if (!document.getElementById('bsa_wizard_steps')) return;
        var roomSelect = document.getElementById('book_ruangan_id');
        var roomHint = document.getElementById('room_type_hint');
        var badgePertemuan = document.getElementById('badge_pertemuan');
        var badgeHunian = document.getElementById('badge_hunian');
        var specPertemuan = document.getElementById('spec_pertemuan_box');
        var specHunian = document.getElementById('spec_hunian_box');
        var modeContainer = document.getElementById('booking_mode_container');
        var checkRecurring = document.getElementById('check_is_recurring');
        var singleContainer = document.getElementById('single_slot_container');
        var recurringContainer = document.getElementById('recurring_slot_container');

        var startInput = document.getElementById('book_tanggal_mulai');
        var endInput = document.getElementById('book_tanggal_selesai');
        var recStart = document.getElementById('rec_tanggal_mulai');
        var recEnd = document.getElementById('rec_tanggal_selesai');
        var hunCiInput = document.getElementById('input_hunian_checkin') || document.querySelector('input[name="hunian_checkin"]');
        var hunCoInput = document.getElementById('input_hunian_checkout') || document.querySelector('input[name="hunian_checkout"]');
        var gladiStartInput = document.getElementById('input_gladi_mulai');
        var gladiEndInput = document.getElementById('input_gladi_selesai');

        var labelMulai = document.getElementById('label_waktu_mulai');
        var labelSelesai = document.getElementById('label_waktu_selesai');

        var now = new Date();
        var pad = function(n) { return (n < 10 ? '0' : '') + n; };
        var roundedMin = Math.ceil(now.getMinutes() / 5) * 5;
        var minNow = new Date(now.getFullYear(), now.getMonth(), now.getDate(), now.getHours(), roundedMin, 0);
        var currentIso = minNow.getFullYear() + '-' + pad(minNow.getMonth()+1) + '-' + pad(minNow.getDate()) + 'T' + pad(minNow.getHours()) + ':' + pad(minNow.getMinutes());
        var currentDate = now.getFullYear() + '-' + pad(now.getMonth()+1) + '-' + pad(now.getDate());

        if (startInput) startInput.min = currentIso;
        if (endInput) endInput.min = (startInput && startInput.value && startInput.value > currentIso) ? startInput.value : currentIso;
        if (hunCiInput) hunCiInput.min = currentIso;
        if (hunCoInput) hunCoInput.min = (hunCiInput && hunCiInput.value && hunCiInput.value > currentIso) ? hunCiInput.value : currentIso;
        if (gladiStartInput) gladiStartInput.min = currentIso;
        if (gladiEndInput) gladiEndInput.min = currentIso;

        var urlParams = new URLSearchParams(window.location.search);
        var preDate = (urlParams.get('date') || '').slice(0, 10);
        if (preDate && /^\d{4}-\d{2}-\d{2}$/.test(preDate) && preDate >= currentDate) {
            var defHour = (preDate === currentDate) ? pad(Math.min(20, now.getHours() + 1)) : '09';
            var defEndHour = pad(Math.min(21, parseInt(defHour, 10) + 2));
            if (startInput && !startInput.value) startInput.value = preDate + 'T' + defHour + ':00';
            if (endInput && !endInput.value) endInput.value = preDate + 'T' + defEndHour + ':00';
        }

        function addOneDayIso(dateStr) {
            if (!dateStr) return '';
            var d = new Date(dateStr + 'T00:00:00');
            if (isNaN(d.getTime())) return dateStr;
            d.setDate(d.getDate() + 1);
            return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
        }

        if (recStart) {
            recStart.min = currentDate;
            recStart.value = (preDate && preDate >= currentDate) ? preDate : currentDate;
        }
        if (recEnd) {
            var initRecMin = addOneDayIso((recStart && recStart.value) ? recStart.value : currentDate);
            recEnd.min = initRecMin;
            recEnd.value = initRecMin;
        }
        if (recStart && recEnd) {
            var onRecStartChange = function() {
                if (recStart.value && recStart.value < currentDate) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Tanggal Sudah Berlalu', 'Tanggal mulai peminjaman berulang tidak boleh di masa lampau.');
                    recStart.value = currentDate;
                }
                if (recStart.value) {
                    var nextDay = addOneDayIso(recStart.value);
                    recEnd.min = nextDay;
                    if (recEnd.value && recEnd.value <= recStart.value) {
                        recEnd.value = nextDay;
                    }
                }
                syncMisaDateBounds();
            };
            var onRecEndChange = function() {
                if (recStart.value && recEnd.value && recEnd.value <= recStart.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Tanggal Tidak Valid', 'Tanggal selesai peminjaman berulang harus lebih besar daripada tanggal mulai.');
                    recEnd.value = addOneDayIso(recStart.value);
                }
                syncMisaDateBounds();
            };
            recStart.addEventListener('change', onRecStartChange);
            recEnd.addEventListener('change', onRecEndChange);
        }

        function isPertemuanSelected() {
            if (!roomSelect || roomSelect.selectedIndex < 0) return true;
            var opt = roomSelect.options[roomSelect.selectedIndex];
            return (opt ? opt.getAttribute('data-tipe') : '') !== 'hunian';
        }

        function snapTo5Minutes(inp) {
            if (!inp || !inp.value) return;
            var parts = inp.value.split('T');
            if (parts.length !== 2) return;
            var hm = parts[1].split(':');
            if (hm.length < 2) return;
            var h = parseInt(hm[0], 10);
            var m = parseInt(hm[1], 10);
            if (isNaN(h) || isNaN(m) || m % 5 === 0) return;
            var snapped = Math.round(m / 5) * 5;
            if (snapped >= 60) {
                snapped = 0;
                h = Math.min(23, h + 1);
            }
            inp.value = parts[0] + 'T' + pad(h) + ':' + pad(snapped);
        }

        function clampMaxTime2130(inp) {
            snapTo5Minutes(inp);
            if (!inp || !inp.value || !isPertemuanSelected()) return;
            var parts = inp.value.split('T');
            if (parts.length === 2 && parts[1] > '21:30') {
                inp.value = parts[0] + 'T21:30';
                if (window.bsaNotify) {
                    window.bsaNotify('warning', 'Batas Jam Operasional', 'Kegiatan ruang pertemuan maksimal hingga pukul 21:30 WIB.');
                }
            }
        }

        function syncMisaDateBounds() {
            var wMisa = document.getElementById('input_waktu_misa');
            if (!wMisa) return;
            var isRec = checkRecurring && checkRecurring.checked;
            if (!isRec && startInput && endInput) {
                if (startInput.value) wMisa.min = startInput.value;
                else wMisa.removeAttribute('min');
                if (endInput.value) wMisa.max = endInput.value;
                else wMisa.removeAttribute('max');
            } else if (isRec) {
                var rStart = document.getElementById('rec_tanggal_mulai');
                var rEnd = document.getElementById('rec_tanggal_selesai');
                var rJm = document.getElementById('rec_jam_mulai');
                var rJs = document.getElementById('rec_jam_selesai');
                if (rStart && rStart.value && rJm && rJm.value) wMisa.min = rStart.value + 'T' + rJm.value;
                if (rEnd && rEnd.value && rJs && rJs.value) wMisa.max = rEnd.value + 'T' + rJs.value;
            }
        }
        syncMisaDateBounds();

        var wMisaInput = document.getElementById('input_waktu_misa');
        if (wMisaInput) {
            wMisaInput.addEventListener('change', function() {
                snapTo5Minutes(wMisaInput);
                if (!wMisaInput.value) return;
                var isRec = checkRecurring && checkRecurring.checked;
                if (!isRec && startInput && startInput.value && endInput && endInput.value) {
                    if (wMisaInput.value < startInput.value || wMisaInput.value > endInput.value) {
                        if (window.bsaNotify) {
                            window.bsaNotify('warning', 'Jadwal Misa di Luar Rentang', 'Jadwal Misa hanya dapat dipilih antara ' + startInput.value.replace('T', ' ') + ' s.d. ' + endInput.value.replace('T', ' ') + '.');
                        }
                        wMisaInput.value = '';
                    }
                } else if (isRec) {
                    var mParts = wMisaInput.value.split('T');
                    var mDate = mParts[0] || '';
                    var mTime = mParts[1] || '';
                    var rStartVal = (document.getElementById('rec_tanggal_mulai') || {}).value || '';
                    var rEndVal = (document.getElementById('rec_tanggal_selesai') || {}).value || '';
                    var rJmVal = (document.getElementById('rec_jam_mulai') || {}).value || '';
                    var rJsVal = (document.getElementById('rec_jam_selesai') || {}).value || '';
                    if ((rStartVal && mDate < rStartVal) || (rEndVal && mDate > rEndVal) || (rJmVal && mTime < rJmVal) || (rJsVal && mTime > rJsVal)) {
                        if (window.bsaNotify) {
                            window.bsaNotify('warning', 'Jadwal Misa di Luar Rentang', 'Jadwal waktu Misa harus berada di dalam rentang tanggal dan jam peminjaman berulang.');
                        }
                        wMisaInput.value = '';
                    }
                }
            });
        }

        if (startInput) {
            snapTo5Minutes(startInput);
            var onStartChange = function() {
                clampMaxTime2130(startInput);
                if (startInput.value && startInput.value < currentIso) {
                    if (window.bsaNotify) {
                        window.bsaNotify('warning', 'Tanggal Sudah Berlalu', 'Waktu mulai peminjaman tidak boleh di masa lampau.');
                    }
                    startInput.value = '';
                }
                if (startInput.value && endInput) {
                    endInput.min = startInput.value;
                    if (endInput.value && endInput.value <= startInput.value) {
                        if (window.bsaNotify) {
                            window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu selesai / check-out harus lebih besar daripada waktu mulai / check-in.');
                        }
                        endInput.value = '';
                    }
                }
                syncMisaDateBounds();
            };
            startInput.addEventListener('change', onStartChange);
            startInput.addEventListener('blur', onStartChange);
        }
        if (endInput) {
            snapTo5Minutes(endInput);
            var onEndChange = function() {
                clampMaxTime2130(endInput);
                if (endInput.value && endInput.value < currentIso) {
                    if (window.bsaNotify) {
                        window.bsaNotify('warning', 'Tanggal Sudah Berlalu', 'Waktu selesai peminjaman tidak boleh di masa lampau.');
                    }
                    endInput.value = '';
                } else if (startInput && startInput.value && endInput.value && endInput.value <= startInput.value) {
                    if (window.bsaNotify) {
                        window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu selesai / check-out harus lebih besar daripada waktu mulai / check-in.');
                    }
                    endInput.value = '';
                }
                syncMisaDateBounds();
            };
            endInput.addEventListener('change', onEndChange);
            endInput.addEventListener('blur', onEndChange);
        }
        if (hunCiInput) {
            var onHunCiChange = function() {
                snapTo5Minutes(hunCiInput);
                if (hunCiInput.value && hunCiInput.value < currentIso) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Tanggal Sudah Berlalu', 'Waktu check-in kamar hunian tidak boleh di masa lampau.');
                    hunCiInput.value = '';
                }
                if (hunCiInput.value && hunCoInput) {
                    hunCoInput.min = hunCiInput.value;
                    if (hunCoInput.value && hunCoInput.value <= hunCiInput.value) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu check-out kamar hunian harus lebih besar daripada waktu check-in.');
                        hunCoInput.value = '';
                    }
                }
            };
            hunCiInput.addEventListener('change', onHunCiChange);
            hunCiInput.addEventListener('blur', onHunCiChange);
        }
        if (hunCoInput) {
            var onHunCoChange = function() {
                snapTo5Minutes(hunCoInput);
                if (hunCiInput && hunCiInput.value && hunCoInput.value && hunCoInput.value <= hunCiInput.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu check-out kamar hunian harus lebih besar daripada waktu check-in.');
                    hunCoInput.value = '';
                }
            };
            hunCoInput.addEventListener('change', onHunCoChange);
            hunCoInput.addEventListener('blur', onHunCoChange);
        }
        if (gladiStartInput) {
            gladiStartInput.addEventListener('change', function() {
                snapTo5Minutes(gladiStartInput);
                if (gladiStartInput.value && gladiEndInput) gladiEndInput.min = gladiStartInput.value;
            });
        }
        if (gladiEndInput) {
            gladiEndInput.addEventListener('change', function() {
                snapTo5Minutes(gladiEndInput);
                if (gladiStartInput && gladiStartInput.value && gladiEndInput.value && gladiEndInput.value <= gladiStartInput.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu selesai gladi resik harus lebih besar daripada waktu mulai.');
                    gladiEndInput.value = '';
                }
            });
        }
        ['rec_jam_mulai', 'rec_jam_selesai'].forEach(function(id) {
            var el = document.getElementById(id);
            if (el) {
                el.addEventListener('change', function() {
                    if (el.value && el.value > '21:30') {
                        el.value = '21:30';
                        if (window.bsaNotify) {
                            window.bsaNotify('warning', 'Batas Jam Operasional', 'Kegiatan ruang pertemuan maksimal hingga pukul 21:30 WIB.');
                        }
                    }
                    syncMisaDateBounds();
                });
            }
        });

        function updateRoomTypeUI() {
            if (!roomSelect) return;
            var selectedOpt = roomSelect.options[roomSelect.selectedIndex];
            var tipe = selectedOpt ? selectedOpt.getAttribute('data-tipe') : '';
            var butuhHunianContainer = document.getElementById('butuh_hunian_toggle_container');
            var checkButuhHunian = document.getElementById('check_butuh_hunian');
            var penDirect = document.getElementById('book_hunian_penghuni_direct');
            var penExtra = document.getElementById('book_hunian_penghuni_extra');

            var btnPreview = document.getElementById('btn_preview_room_info');
            if (!tipe) {
                if (btnPreview) btnPreview.style.display = 'none';
                if (roomHint) roomHint.style.display = 'none';
                if (specPertemuan) specPertemuan.style.display = 'none';
                if (specHunian) specHunian.style.display = 'none';
                if (butuhHunianContainer) butuhHunianContainer.style.display = 'none';
                if (modeContainer) modeContainer.style.display = 'none';
                return;
            }

            if (btnPreview) btnPreview.style.display = 'inline-flex';
            if (roomHint) roomHint.style.display = 'inline-block';

            if (tipe === 'hunian') {
                if (badgePertemuan) badgePertemuan.style.display = 'none';
                if (badgeHunian) badgeHunian.style.display = 'inline-block';
                if (specPertemuan) specPertemuan.style.display = 'none';
                if (specHunian) specHunian.style.display = 'block';
                if (butuhHunianContainer) butuhHunianContainer.style.display = 'none';
                if (checkButuhHunian) checkButuhHunian.checked = false;
                window.toggleHunianExtraBox(false);
                if (penDirect) penDirect.disabled = false;
                if (penExtra) penExtra.disabled = true;
                if (modeContainer) modeContainer.style.display = 'none';
                if (checkRecurring) checkRecurring.checked = false;
                toggleRecurringUI(false);

                if (labelMulai) labelMulai.innerText = 'Waktu Check-In (Mulai) *';
                if (labelSelesai) labelSelesai.innerText = 'Waktu Check-Out (Selesai) *';
            } else {
                if (badgePertemuan) badgePertemuan.style.display = 'inline-block';
                if (badgeHunian) badgeHunian.style.display = 'none';
                if (specPertemuan) specPertemuan.style.display = 'block';
                if (specHunian) specHunian.style.display = 'none';

                var isIgnatius = selectedOpt && /ignatius/i.test(selectedOpt.textContent || '');
                var lblSec = document.getElementById('layout_section_label');
                var d1 = document.getElementById('layout_desc_1');
                var d2 = document.getElementById('layout_desc_2');
                var d3 = document.getElementById('layout_desc_3');
                var d4 = document.getElementById('layout_desc_4');
                if (lblSec) {
                    lblSec.innerHTML = isIgnatius
                        ? 'LAYOUT KHUSUS Ruang Ignatius <span class="text-muted fw-normal">(Pilih salah satu denah di bawah)</span>'
                        : 'Tata Letak Ruangan (Layout) <span class="text-muted fw-normal">(Pilih salah satu denah di bawah)</span>';
                }
                if (d1) d1.textContent = isIgnatius ? 'R. Ignatius - Meja Kursi / Kelas (30 Meja · Standar)' : 'Classroom (Meja & Kursi · Standar)';
                if (d2) d2.textContent = isIgnatius ? 'R. Ignatius - Kursi Tanpa Meja (Menghadap Proyektor)' : 'Theater (Kursi Tanpa Meja)';
                if (d3) d3.textContent = isIgnatius ? 'R. Ignatius - Set Meja Kursi Kelompok (2 Meja + 4 Kursi)' : 'Kelompok (Set Meja & Kursi)';
                if (d4) d4.textContent = isIgnatius ? 'R. Ignatius - Talkshow / Letter U' : 'U-Shape / Talkshow (Letter U)';
                if (butuhHunianContainer) butuhHunianContainer.style.display = 'block';
                if (penDirect) penDirect.disabled = true;
                if (penExtra) penExtra.disabled = false;
                if (modeContainer) modeContainer.style.display = 'block';

                if (labelMulai) labelMulai.innerText = 'Waktu Mulai Acara *';
                if (labelSelesai) labelSelesai.innerText = 'Waktu Selesai Acara *';
            }
        }

        function toggleRecurringUI(isRec) {
            if (isRec) {
                if (singleContainer) singleContainer.style.display = 'none';
                if (recurringContainer) recurringContainer.style.display = 'block';
                if (startInput) startInput.required = false;
                if (endInput) endInput.required = false;
                if (recStart) recStart.required = true;
                if (recEnd) recEnd.required = true;
            } else {
                if (singleContainer) singleContainer.style.display = 'block';
                if (recurringContainer) recurringContainer.style.display = 'none';
                if (startInput) startInput.required = true;
                if (endInput) endInput.required = true;
                if (recStart) recStart.required = false;
                if (recEnd) recEnd.required = false;
            }
        }

        if (roomSelect) {
            roomSelect.addEventListener('change', updateRoomTypeUI);
            updateRoomTypeUI();
        }
        bindHunianCapacityLimits(
            document.getElementById('select_hunian_ruangan_main'),
            document.getElementById('input_hunian_jumlah_kamar_main'),
            document.getElementById('book_hunian_penghuni_extra')
        );
        bindHunianCapacityLimits(
            roomSelect,
            document.querySelector('#spec_hunian_box input[name="jumlah_unit"]'),
            document.getElementById('book_hunian_penghuni_direct')
        );

        if (checkRecurring) {
            checkRecurring.addEventListener('change', function() {
                toggleRecurringUI(checkRecurring.checked);
            });
        }

        var checkMisa = document.getElementById('check_ada_misa');
        if (checkMisa) {
            checkMisa.addEventListener('change', function() {
                window.toggleMisaInputs(this.checked);
            });
            window.toggleMisaInputs(checkMisa.checked);
        }

        var checkKatering = document.getElementById('check_ada_katering');
        if (checkKatering) {
            checkKatering.addEventListener('change', function() {
                window.toggleKateringHint(this.checked);
            });
            window.toggleKateringHint(checkKatering.checked);
        }

        var currentWizardStep = 1;

        function validateWizardStep(stepNum) {
            var container = document.getElementById('wizard_step_' + stepNum);
            if (!container) return true;
            var fields = container.querySelectorAll('input, select, textarea');
            for (var i = 0; i < fields.length; i++) {
                var f = fields[i];
                if (f.disabled || f.offsetParent === null) continue;
                if (!f.checkValidity()) {
                    f.reportValidity();
                    return false;
                }
            }
            if (stepNum === 1) {
                var isRecStep1 = checkRecurring && checkRecurring.checked;
                if (!isRecStep1) {
                    if (startInput && startInput.value && startInput.value < currentIso) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Tanggal Sudah Berlalu', 'Waktu mulai peminjaman tidak boleh di masa lampau.');
                        startInput.focus();
                        return false;
                    }
                    if (startInput && endInput && startInput.value && endInput.value && endInput.value <= startInput.value) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Tidak Valid', 'Waktu selesai / check-out harus lebih besar daripada waktu mulai / check-in.');
                        endInput.focus();
                        return false;
                    }
                } else {
                    if (recStart && recEnd && recStart.value && recEnd.value && recEnd.value <= recStart.value) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Tanggal Tidak Valid', 'Tanggal selesai peminjaman berulang harus lebih besar daripada tanggal mulai.');
                        recEnd.focus();
                        return false;
                    }
                    var rJmChk = document.getElementById('rec_jam_mulai');
                    var rJsChk = document.getElementById('rec_jam_selesai');
                    if (rJmChk && rJsChk && rJmChk.value && rJsChk.value && rJsChk.value <= rJmChk.value) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Jam Tidak Valid', 'Jam selesai harian harus lebih besar daripada jam mulai harian.');
                        rJsChk.focus();
                        return false;
                    }
                }
                if (hunCiInput && hunCoInput && hunCiInput.value && hunCoInput.value && hunCoInput.value <= hunCiInput.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Rentang Waktu Hunian Tidak Valid', 'Waktu check-out kamar hunian tambahan harus lebih besar daripada waktu check-in.');
                    hunCoInput.focus();
                    return false;
                }
                if (isPertemuanSelected()) {
                    var isRecOp = checkRecurring && checkRecurring.checked;
                    if (!isRecOp) {
                        var sTime = (startInput && startInput.value) ? (startInput.value.split('T')[1] || '') : '';
                        var eTime = (endInput && endInput.value) ? (endInput.value.split('T')[1] || '') : '';
                        if ((sTime && sTime > '21:30') || (eTime && eTime > '21:30')) {
                            if (window.bsaNotify) window.bsaNotify('warning', 'Batas Jam Operasional', 'Waktu kegiatan ruang pertemuan maksimal hingga pukul 21:30 WIB.');
                            if (eTime > '21:30' && endInput) endInput.focus();
                            else if (startInput) startInput.focus();
                            return false;
                        }
                    } else {
                        var rJmOp = (document.getElementById('rec_jam_mulai') || {}).value || '';
                        var rJsOp = (document.getElementById('rec_jam_selesai') || {}).value || '';
                        if ((rJmOp && rJmOp > '21:30') || (rJsOp && rJsOp > '21:30')) {
                            if (window.bsaNotify) window.bsaNotify('warning', 'Batas Jam Operasional', 'Jam kegiatan harian ruang pertemuan maksimal hingga pukul 21:30 WIB.');
                            return false;
                        }
                    }
                }
                if (checkMisa && checkMisa.checked) {
                    var wMisa = document.getElementById('input_waktu_misa');
                    var nPastor = document.getElementById('input_nama_pastor');
                    var tMisa = document.getElementById('input_tempat_misa');
                    if ((wMisa && !wMisa.value) || (nPastor && !nPastor.value.trim()) || (tMisa && !tMisa.value)) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Lengkapi Data Misa', 'Opsi Perayaan Misa aktif. Mohon lengkapi Jadwal Waktu Misa, Nama Pastor, dan Ruangan Misa.');
                        if (wMisa && !wMisa.value) wMisa.focus();
                        else if (nPastor && !nPastor.value.trim()) nPastor.focus();
                        else if (tMisa) tMisa.focus();
                        return false;
                    }
                    var isRecMisa = checkRecurring && checkRecurring.checked;
                    if (!isRecMisa && wMisa && wMisa.value && startInput && startInput.value && endInput && endInput.value) {
                        if (wMisa.value < startInput.value || wMisa.value > endInput.value) {
                            if (window.bsaNotify) window.bsaNotify('warning', 'Jadwal Misa Tidak Sesuai', 'Jadwal waktu Misa hanya dapat dipilih di dalam rentang waktu peminjaman ruangan (' + startInput.value.replace('T', ' ') + ' s.d. ' + endInput.value.replace('T', ' ') + ').');
                            wMisa.focus();
                            return false;
                        }
                    } else if (isRecMisa && wMisa && wMisa.value) {
                        var mParts = wMisa.value.split('T');
                        var mDate = mParts[0] || '';
                        var mTime = mParts[1] || '';
                        var rStartVal = (document.getElementById('rec_tanggal_mulai') || {}).value || '';
                        var rEndVal = (document.getElementById('rec_tanggal_selesai') || {}).value || '';
                        var rJmVal = (document.getElementById('rec_jam_mulai') || {}).value || '';
                        var rJsVal = (document.getElementById('rec_jam_selesai') || {}).value || '';
                        if ((rStartVal && mDate < rStartVal) || (rEndVal && mDate > rEndVal) || (rJmVal && mTime < rJmVal) || (rJsVal && mTime > rJsVal)) {
                            if (window.bsaNotify) window.bsaNotify('warning', 'Jadwal Misa Tidak Sesuai', 'Jadwal waktu Misa harus berada di dalam rentang tanggal dan jam peminjaman berulang yang dipilih.');
                            wMisa.focus();
                            return false;
                        }
                    }
                }
                if (checkKatering && checkKatering.checked) {
                    var tKon = document.getElementById('input_tempat_konsumsi');
                    var cKon = document.getElementById('input_catatan_konsumsi');
                    if ((tKon && !tKon.value) || (cKon && !cKon.value.trim())) {
                        if (window.bsaNotify) window.bsaNotify('warning', 'Lengkapi Data Konsumsi', 'Opsi Katering / Konsumsi aktif. Mohon lengkapi Tempat Penyajian dan Catatan Jadwal Saji.');
                        if (tKon && !tKon.value) tKon.focus();
                        else if (cKon) cKon.focus();
                        return false;
                    }
                }
            }
            return true;
        }

        window.populateReviewSummary = function() {
            var valOf = function(sel) {
                var el = document.querySelector(sel);
                return el && el.value ? el.value.trim() : '';
            };
            var textOfSelect = function(sel) {
                var el = document.querySelector(sel);
                if (!el || el.selectedIndex < 0) return '-';
                return el.options[el.selectedIndex].text.trim();
            };

            var picNamaAkun = document.getElementById('pic_nama_akun');
            var picName = picNamaAkun ? picNamaAkun.value : (valOf('#pic_guest_name') || '-');
            var picOrg = valOf('input[name="organization"]') || valOf('#pic_guest_org') || '-';
            var picPhone = valOf('#pic_phone') || '-';
            var picEmail = document.getElementById('pic_email_akun') ? document.getElementById('pic_email_akun').value : (valOf('#pic_guest_email') || '-');
            var picJabatan = valOf('input[name="jabatan"]') || valOf('#pic_guest_jabatan') || '-';

            document.getElementById('rev_pic_name').innerText = picName + (picJabatan && picJabatan !== '-' ? ' (' + picJabatan + ')' : '');
            document.getElementById('rev_pic_org').innerText = picOrg;
            document.getElementById('rev_pic_phone').innerText = picPhone;
            document.getElementById('rev_pic_meta').innerText = picEmail;

            document.getElementById('rev_event_name').innerText = valOf('input[name="name"]') || '-';
            var checkedJenisList = [];
            document.querySelectorAll('input[name="jenis_kegiatan"]:checked').forEach(function(cb) {
                if (cb.value === 'Yang lain') {
                    var lainVal = valOf('#input_jenis_lain');
                    checkedJenisList.push(lainVal || 'Lainnya');
                } else {
                    checkedJenisList.push(cb.value);
                }
            });
            var lingkupVal = valOf('select[name="lingkup_kegiatan"]');
            if (lingkupVal === 'Yang lain') lingkupVal = valOf('#input_lingkup_lain') || 'Lainnya';
            document.getElementById('rev_event_type').innerText =
                (checkedJenisList.length ? checkedJenisList.join(', ') : '-') + (lingkupVal ? (' · ' + lingkupVal) : '');
            var pax = valOf('input[name="jumlah_peserta"]');
            document.getElementById('rev_event_pax').innerText = pax ? (pax + ' Orang') : '-';

            var butuhHunian = document.getElementById('check_butuh_hunian');
            var revHunianEl = document.getElementById('rev_hunian');
            if (butuhHunian && butuhHunian.checked) {
                var hunItems = [];
                var totKamar = 0;
                var totPenghuni = 0;
                var pushHunItem = function(roomLabel, kamarStr, orgStr, ciStr, coStr) {
                    if (!roomLabel || roomLabel.indexOf('-- Pilih') === 0) return;
                    var cleanName = roomLabel.split(' · ')[0].trim();
                    var kNum = parseInt(kamarStr || '1', 10) || 1;
                    var oNum = parseInt(orgStr || '0', 10) || 0;
                    totKamar += kNum;
                    totPenghuni += oNum;
                    var sched = (ciStr && coStr) ? (' · ' + ciStr.replace('T', ' ') + ' s.d. ' + coStr.replace('T', ' ')) : '';
                    hunItems.push('<div class="mb-1"><strong>' + cleanName + '</strong> (' + kNum + ' Kamar, ' + (oNum || '-') + ' Penghuni)<div class="small text-muted" style="font-size:0.78rem;">' + (sched ? ('Check-In/Out: ' + ciStr.replace('T', ' ') + ' s.d. ' + coStr.replace('T', ' ')) : 'Jadwal check-in/out belum diisi') + '</div></div>');
                };
                pushHunItem(
                    textOfSelect('#select_hunian_ruangan_main'),
                    valOf('#input_hunian_jumlah_kamar_main') || '1',
                    valOf('#book_hunian_penghuni_extra') || '0',
                    valOf('#input_hunian_checkin'),
                    valOf('#input_hunian_checkout')
                );
                document.querySelectorAll('#extra_hunian_rows_container .extra-hunian-row').forEach(function(row) {
                    var s = row.querySelector('select[name="extra_hunian_ruangan_id"]');
                    var rText = (s && s.selectedIndex >= 0) ? s.options[s.selectedIndex].text.trim() : '';
                    var k = row.querySelector('input[name="extra_hunian_jumlah_kamar"]');
                    var o = row.querySelector('input[name="extra_hunian_jumlah_penghuni"]');
                    var ci = row.querySelector('input[name="extra_hunian_checkin"]');
                    var co = row.querySelector('input[name="extra_hunian_checkout"]');
                    pushHunItem(rText, k ? k.value : '1', o ? o.value : '0', ci ? ci.value : '', co ? co.value : '');
                });
                if (hunItems.length > 1) {
                    hunItems.push('<div class="small fw-semibold bsa-text-cocoa pt-1 border-top" style="border-color:#E6DDD0 !important;">Total: ' + totKamar + ' Kamar · ' + totPenghuni + ' Penghuni</div>');
                }
                revHunianEl.innerHTML = hunItems.length ? hunItems.join('') : 'Belum dipilih';
            } else {
                revHunianEl.innerText = 'Tidak ada';
            }

            var extraLines = [];
            if (checkMisa && checkMisa.checked) {
                var wMisaTxt = (valOf('#input_waktu_misa') || '').replace('T', ' ');
                var misaParts = [
                    valOf('#input_nama_pastor') || 'Pastor belum diisi',
                    valOf('#input_tempat_misa') || '-'
                ];
                if (wMisaTxt) misaParts.unshift(wMisaTxt);
                extraLines.push('<div><strong>Misa Kudus:</strong> ' + misaParts.join(' · ') + '</div>');
            }
            if (checkKatering && checkKatering.checked) {
                var konParts = [];
                var sumberKon = textOfSelect('select[name="sumber_katering"]');
                if (sumberKon && sumberKon !== '-') konParts.push(sumberKon);
                var penyajianKon = [];
                document.querySelectorAll('input[name="jenis_penyajian_konsumsi"]:checked').forEach(function(cb) { penyajianKon.push(cb.value); });
                if (penyajianKon.length) konParts.push(penyajianKon.join(', '));
                var katKon = [];
                document.querySelectorAll('input[name="kategori_konsumsi"]:checked').forEach(function(cb) { katKon.push(cb.value); });
                if (katKon.length) konParts.push(katKon.join(', '));
                var tmpKon = valOf('#input_tempat_konsumsi');
                if (tmpKon) konParts.push('Lokasi: ' + tmpKon);
                var catKon = valOf('#input_catatan_konsumsi');
                if (catKon) konParts.push('Catatan: ' + catKon);
                extraLines.push('<div><strong>Konsumsi:</strong> ' + (konParts.join(' · ') || '-') + '</div>');
            }
            var sarprasItems = [];
            document.querySelectorAll('input[name^="fasilitas_qty_"]').forEach(function(inp) {
                if (!inp.disabled && parseInt(inp.value || '0', 10) > 0) {
                    var facName = inp.getAttribute('data-fac-name') || 'Fasilitas';
                    sarprasItems.push(facName + ' x' + inp.value);
                }
            });
            var cbLain = document.getElementById('cb_sarpras_lain');
            if (cbLain && cbLain.checked && valOf('#input_sarpras_lain')) {
                sarprasItems.push(valOf('#input_sarpras_lain'));
            }
            if (sarprasItems.length) {
                extraLines.push('<div><strong>Sarpras Tambahan:</strong> ' + sarprasItems.join(', ') + '</div>');
            }
            var cbGladi = document.getElementById('check_ada_gladi');
            if (cbGladi && cbGladi.checked) {
                var gMulai = (valOf('#input_gladi_mulai') || '-').replace('T', ' ');
                var gSelesai = (valOf('#input_gladi_selesai') || '-').replace('T', ' ');
                extraLines.push('<div><strong>Gladi Resik:</strong> ' + gMulai + ' s.d. ' + gSelesai + '</div>');
            }
            var transItems = [];
            document.querySelectorAll('input[name="transportasi"]:checked').forEach(function(cb) { transItems.push(cb.value); });
            if (transItems.length) {
                extraLines.push('<div><strong>Transportasi:</strong> ' + transItems.join(', ') + '</div>');
            }
            var namaRek = valOf('input[name="nama_rekomendasi"]');
            var jabRek = valOf('input[name="jabatan_rekomendasi"]');
            if (namaRek) {
                extraLines.push('<div><strong>Pemberi Rekomendasi:</strong> ' + namaRek + (jabRek ? (' (' + jabRek + ')') : '') + '</div>');
            }
            document.getElementById('rev_extras').innerHTML = extraLines.length
                ? ('<div class="d-flex flex-column gap-1">' + extraLines.join('') + '</div>')
                : 'Tidak ada kebutuhan tambahan';

            var roomsHtml = '';
            var mainRoomName = textOfSelect('#book_ruangan_id');
            var isRec = checkRecurring && checkRecurring.checked;
            var schedText = '';
            if (isRec) {
                var hariMap = { '1': 'Sen', '2': 'Sel', '3': 'Rab', '4': 'Kam', '5': 'Jum', '6': 'Sab', '7': 'Min' };
                var hariList = [];
                document.querySelectorAll('input[name="hari_aktif"]:checked').forEach(function(cb) {
                    if (hariMap[cb.value]) hariList.push(hariMap[cb.value]);
                });
                schedText = (valOf('#rec_tanggal_mulai') || '-') + ' s.d. ' + (valOf('#rec_tanggal_selesai') || '-') + ' · ' + (valOf('#rec_jam_mulai') || '') + '–' + (valOf('#rec_jam_selesai') || '') + (hariList.length ? (' (' + hariList.join(', ') + ')') : '');
            } else {
                schedText = (valOf('#book_tanggal_mulai') || '-').replace('T', ' ') + ' s.d. ' + (valOf('#book_tanggal_selesai') || '-').replace('T', ' ');
            }
            var layoutChecked = document.querySelector('input[name="layout_ruangan"]:checked');
            var layoutLabel = '';
            if (layoutChecked && isPertemuanSelected()) {
                var lCard = layoutChecked.closest('.bsa-layout-card');
                var lDesc = lCard ? lCard.querySelector('.bsa-layout-desc') : null;
                if (lDesc) layoutLabel = ' · Layout: ' + lDesc.textContent.trim();
            }
            var notes = valOf('#input_alasan') || 'Tidak ada catatan khusus';
            roomsHtml += '<div class="bsa-review-room-box">' +
                '<div class="bsa-review-label">RUANGAN UTAMA</div>' +
                '<div class="fw-bold bsa-text-espresso mb-1">' + mainRoomName + '</div>' +
                '<div class="small text-muted mb-1">' + schedText + layoutLabel + '</div>' +
                '<div class="small text-muted">Catatan: ' + notes + '</div>' +
            '</div>';

            document.querySelectorAll('#extra_bookings_container .extra-booking-card').forEach(function(card, idx) {
                var exSel = card.querySelector('select[name="extra_ruangan_id"]');
                var exRoom = (exSel && exSel.selectedIndex >= 0) ? exSel.options[exSel.selectedIndex].text.trim() : '-';
                var exStart = card.querySelector('input[name="extra_tanggal_mulai"]');
                var exEnd = card.querySelector('input[name="extra_tanggal_selesai"]');
                var exSched = ((exStart && exStart.value) ? exStart.value.replace('T', ' ') : '-') + ' s.d. ' + ((exEnd && exEnd.value) ? exEnd.value.replace('T', ' ') : '-');
                roomsHtml += '<div class="bsa-review-room-box">' +
                    '<div class="bsa-review-label">RUANGAN TAMBAHAN #' + (idx + 1) + '</div>' +
                    '<div class="fw-bold bsa-text-espresso mb-1">' + exRoom + '</div>' +
                    '<div class="small text-muted">' + exSched + '</div>' +
                '</div>';
            });
            document.getElementById('rev_rooms_list').innerHTML = roomsHtml;

            var docNames = [];
            document.querySelectorAll('#wizard_step_1 input[type="file"]').forEach(function(fi) {
                if (fi.files && fi.files.length > 0) {
                    for (var j = 0; j < fi.files.length; j++) {
                        docNames.push(fi.files[j].name);
                    }
                }
            });
            document.getElementById('rev_docs').innerText = docNames.length ? docNames.join(', ') : 'Tidak ada berkas yang diunggah.';
        };

        window.goToStep = function(targetStep) {
            if (targetStep > currentWizardStep) {
                for (var s = currentWizardStep; s < targetStep; s++) {
                    if (!validateWizardStep(s)) return false;
                }
            }
            currentWizardStep = targetStep;
            [1, 2, 3].forEach(function(n) {
                var pane = document.getElementById('wizard_step_' + n);
                if (pane) pane.style.display = (n === targetStep) ? 'block' : 'none';
            });
            document.querySelectorAll('#bsa_wizard_steps .bsa-wizard-step').forEach(function(el) {
                var s = parseInt(el.getAttribute('data-step'), 10);
                el.classList.remove('active', 'done');
                if (s === targetStep) el.classList.add('active');
                else if (s < targetStep) el.classList.add('done');
            });
            if (targetStep === 3) {
                window.populateReviewSummary();
            }
            window.scrollTo({ top: 0, behavior: 'smooth' });
            return true;
        };

        window.openRoomPreviewModal = function() {
            if (!roomSelect || !roomSelect.value) return;
            var opt = roomSelect.options[roomSelect.selectedIndex];
            if (!opt) return;
            var roomId = opt.value;
            var rName = opt.getAttribute('data-name') || opt.textContent.trim();
            var rKode = opt.getAttribute('data-kode') || 'ROOM';
            var rTipe = opt.getAttribute('data-tipe') || 'pertemuan';
            var rLantai = opt.getAttribute('data-lantai') || '1';
            var rKap = opt.getAttribute('data-kapasitas') || '-';
            var rBed = opt.getAttribute('data-bed') || 'Twin Bed';
            var rMaxUnit = opt.getAttribute('data-maxunit') || '1';
            var rFas = opt.getAttribute('data-fasilitas') || '';
            var imgHolder = document.getElementById('room_img_data_' + roomId);
            var imgSrc = imgHolder ? (imgHolder.getAttribute('data-src') || '') : '';

            var wrap = document.createElement('div');
            wrap.style.textAlign = 'left';

            if (imgSrc) {
                var img = document.createElement('img');
                img.src = imgSrc;
                img.alt = rName;
                img.style.width = '100%';
                img.style.height = 'auto';
                img.style.maxHeight = '55vh';
                img.style.objectFit = 'contain';
                img.style.backgroundColor = '#FAF7F2';
                img.style.borderRadius = '12px';
                img.style.marginBottom = '14px';
                img.style.border = '1px solid #D7C9B8';
                wrap.appendChild(img);
            } else {
                var ph = document.createElement('div');
                ph.style.padding = '28px 16px';
                ph.style.borderRadius = '12px';
                ph.style.backgroundColor = '#FAF7F2';
                ph.style.border = '1px dashed #D7C9B8';
                ph.style.textAlign = 'center';
                ph.style.color = '#7D5A44';
                ph.style.marginBottom = '14px';
                ph.style.fontSize = '0.85rem';
                ph.textContent = 'Foto ruangan belum tersedia di katalog.';
                wrap.appendChild(ph);
            }

            var meta = document.createElement('div');
            meta.style.display = 'flex';
            meta.style.flexWrap = 'wrap';
            meta.style.gap = '6px';
            meta.style.marginBottom = '10px';
            var badges = [
                rKode,
                'Lantai ' + rLantai,
                rTipe === 'hunian' ? ('Hunian · ' + rMaxUnit + ' Kamar (' + rBed + ') · Maks ' + rKap + ' Tamu/Kamar') : ('Pertemuan · Kapasitas ' + rKap + ' Kursi')
            ];
            badges.forEach(function(txt) {
                var sp = document.createElement('span');
                sp.textContent = txt;
                sp.style.display = 'inline-block';
                sp.style.padding = '3px 10px';
                sp.style.borderRadius = '999px';
                sp.style.fontSize = '0.76rem';
                sp.style.fontWeight = '600';
                sp.style.backgroundColor = '#FAF7F2';
                sp.style.color = '#4A342A';
                sp.style.border = '1px solid #D7C9B8';
                meta.appendChild(sp);
            });
            wrap.appendChild(meta);

            var fasBox = document.createElement('div');
            fasBox.style.fontSize = '0.82rem';
            fasBox.style.color = '#4A342A';
            var fasLbl = document.createElement('strong');
            fasLbl.textContent = 'Fasilitas Bawaan: ';
            fasBox.appendChild(fasLbl);
            fasBox.appendChild(document.createTextNode(rFas ? rFas : 'Tidak ada keterangan fasilitas tambahan.'));
            wrap.appendChild(fasBox);

            if (window.ensureSwalLoaded) {
                window.ensureSwalLoaded().then(function(SwalLib) {
                    if (!SwalLib) {
                        alert(rName + ' (' + rKode + ')\n' + badges.join(' · ') + '\nFasilitas: ' + (rFas || '-'));
                        return;
                    }
                    SwalLib.fire({
                        title: rName,
                        html: wrap,
                        width: 600,
                        confirmButtonText: 'Tutup',
                        confirmButtonColor: '#4A342A'
                    });
                });
            }
        };

        window.saveAsDraftNow = function() {
            var nameEl = document.getElementById('main_booking_name');
            var roomEl = document.getElementById('book_ruangan_id');
            if (!nameEl || !nameEl.value.trim()) {
                if (window.bsaNotify) window.bsaNotify('warning', 'Nama Acara Wajib Diisi', 'Isi minimal Nama Kegiatan, Ruangan, dan Jadwal sebelum menyimpan sebagai Draft.');
                if (nameEl) nameEl.focus();
                return;
            }
            if (!roomEl || !roomEl.value) {
                if (window.bsaNotify) window.bsaNotify('warning', 'Ruangan Belum Dipilih', 'Pilih ruangan terlebih dahulu sebelum menyimpan sebagai Draft.');
                if (roomEl) roomEl.focus();
                return;
            }
            var isRec = checkRecurring && checkRecurring.checked;
            if (!isRec) {
                if (!startInput || !startInput.value || !endInput || !endInput.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Jadwal Belum Lengkap', 'Isi Waktu Mulai dan Waktu Selesai terlebih dahulu sebelum menyimpan sebagai Draft.');
                    return;
                }
                if (endInput.value <= startInput.value) {
                    if (window.bsaNotify) window.bsaNotify('warning', 'Jadwal Tidak Valid', 'Waktu selesai harus lebih besar daripada waktu mulai.');
                    return;
                }
            }
            var draftFlag = document.getElementById('input_save_as_draft');
            var formEl = document.querySelector('form[action="/peminjaman/book/submit"]');
            if (!formEl) return;
            var doSubmitDraft = function() {
                if (draftFlag) draftFlag.value = '1';
                formEl.dataset.bsaConfirmed = '1';
                formEl.submit();
            };
            if (window.ensureSwalLoaded) {
                window.ensureSwalLoaded().then(function(SwalLib) {
                    if (!SwalLib) {
                        if (confirm('Simpan pengajuan ini sebagai Draft? Anda dapat melanjutkannya kapan saja melalui halaman Profil & Riwayat.')) doSubmitDraft();
                        return;
                    }
                    SwalLib.fire({
                        icon: 'question',
                        title: 'Simpan sebagai Draft?',
                        text: 'Pengajuan akan disimpan di riwayat Anda sebagai Draft (belum dikirim ke administrator) dan dapat dilanjutkan kapan saja.',
                        showCancelButton: true,
                        confirmButtonText: 'Ya, Simpan Draft',
                        cancelButtonText: 'Batal',
                        confirmButtonColor: '#4A342A',
                        cancelButtonColor: '#7D5A44',
                        reverseButtons: true
                    }).then(function(res) {
                        if (res.isConfirmed) doSubmitDraft();
                    });
                });
            } else {
                doSubmitDraft();
            }
        };

        var bookingFormEl = document.querySelector('form[action="/peminjaman/book/submit"]');
        if (bookingFormEl) {
            bookingFormEl.addEventListener('submit', function(e) {
                var draftFlag = document.getElementById('input_save_as_draft');
                if (draftFlag && draftFlag.value === '1') {
                    return true;
                }
                var acc = document.getElementById('cb_accuracy_confirmed');
                if (acc && !acc.checked) {
                    e.preventDefault();
                    if (window.bsaNotify) window.bsaNotify('warning', 'Konfirmasi Diperlukan', 'Mohon centang pernyataan "DATA SUDAH BENAR" sebelum mengirim permohonan.');
                    acc.focus();
                    return false;
                }
                if (!validateWizardStep(1)) {
                    e.preventDefault();
                    window.goToStep(1);
                    return false;
                }
                if (!validateWizardStep(2)) {
                    e.preventDefault();
                    window.goToStep(2);
                    return false;
                }
                if (bookingFormEl.dataset.bsaConfirmed !== '1' && window.bsaConfirmSubmit) {
                    e.preventDefault();
                    window.bsaConfirmSubmit(bookingFormEl, {
                        icon: 'question',
                        title: 'Kirim Pengajuan Peminjaman?',
                        text: 'Pastikan seluruh data acara, jadwal, dan data PIC sudah benar sebelum dikirim.',
                        confirmText: 'Ya, Ajukan',
                        cancelText: 'Periksa Kembali',
                        confirmColor: '#4A342A'
                    });
                    return false;
                }
            });
        }

        var radioPastorals = document.querySelectorAll('input[name="is_kegiatan_pastoral"]');
        radioPastorals.forEach(function(r) {
            r.addEventListener('change', function() {
                window.togglePastoralDocs(this.value === '1');
            });
            if (r.checked) {
                window.togglePastoralDocs(r.value === '1');
            }
        });

        var bridge = document.getElementById('reorder_data_bridge');
        if (bridge) {
            var lingkup = bridge.getAttribute('data-lingkup') || '';
            var selLingkup = document.getElementById('select_lingkup_kegiatan');
            if (selLingkup && lingkup) {
                var foundOpt = false;
                for (var i = 0; i < selLingkup.options.length; i++) {
                    if (selLingkup.options[i].value === lingkup) {
                        selLingkup.selectedIndex = i;
                        foundOpt = true;
                        break;
                    }
                }
                if (!foundOpt) {
                    selLingkup.value = 'Yang lain';
                    window.toggleLingkupLain('Yang lain');
                    var inpLain = document.getElementById('input_lingkup_lain');
                    if (inpLain) inpLain.value = lingkup;
                }
            }

            var jenisStr = bridge.getAttribute('data-jenis') || '';
            if (jenisStr) {
                var jenisArr = jenisStr.split(',').map(function(s) { return s.trim(); }).filter(Boolean);
                var matchedAll = [];
                document.querySelectorAll('input[name="jenis_kegiatan"]').forEach(function(cb) {
                    var isMatch = jenisArr.indexOf(cb.value) > -1;
                    cb.checked = isMatch;
                    if (isMatch) matchedAll.push(cb.value);
                });
                var leftovers = jenisArr.filter(function(j) { return matchedAll.indexOf(j) === -1; });
                if (leftovers.length > 0) {
                    var cbLain = document.getElementById('cb_jenis_lain');
                    var inpJL = document.getElementById('input_jenis_lain');
                    if (cbLain) cbLain.checked = true;
                    window.toggleJenisLain(true);
                    if (inpJL) inpJL.value = leftovers.join(', ');
                }
            }

            var layoutVal = bridge.getAttribute('data-layout') || '';
            if (layoutVal) {
                document.querySelectorAll('input[name="layout_ruangan"]').forEach(function(rad) {
                    if (rad.value === layoutVal) rad.checked = true;
                });
            }

            var transStr = bridge.getAttribute('data-transport') || '';
            if (transStr) {
                var transArr = transStr.split(',').map(function(s) { return s.trim(); }).filter(Boolean);
                document.querySelectorAll('input[name="transportasi"]').forEach(function(cb) {
                    cb.checked = transArr.indexOf(cb.value) > -1;
                });
            }

            var sarprasStr = bridge.getAttribute('data-sarpras') || '';
            if (sarprasStr) {
                var sArr = sarprasStr.split(',').map(function(s) { return s.trim(); }).filter(Boolean);
                var matchedS = [];
                document.querySelectorAll('input[name="sarpras_tambahan"]').forEach(function(cb) {
                    var m = sArr.indexOf(cb.value) > -1;
                    cb.checked = m;
                    if (m) matchedS.push(cb.value);
                });
                var leftS = sArr.filter(function(x) { return matchedS.indexOf(x) === -1; });
                if (leftS.length > 0) {
                    var cbSL = document.getElementById('cb_sarpras_lain');
                    var inpSL = document.getElementById('input_sarpras_lain');
                    if (cbSL) cbSL.checked = true;
                    window.toggleSarprasLain(true);
                    if (inpSL) inpSL.value = leftS.join(', ');
                }
            }

            var sumberKat = bridge.getAttribute('data-sumber-katering') || '';
            var selSumber = document.getElementById('input_sumber_katering');
            if (selSumber && sumberKat) selSumber.value = sumberKat;

            var penyajianStr = bridge.getAttribute('data-penyajian') || '';
            if (penyajianStr) {
                var pArr = penyajianStr.split(',').map(function(s) { return s.trim(); }).filter(Boolean);
                document.querySelectorAll('input[name="jenis_penyajian_konsumsi"]').forEach(function(cb) {
                    cb.checked = pArr.indexOf(cb.value) > -1;
                });
            }

            var katKonStr = bridge.getAttribute('data-kat-konsumsi') || '';
            if (katKonStr) {
                var kArr = katKonStr.split(',').map(function(s) { return s.trim(); }).filter(Boolean);
                document.querySelectorAll('input[name="kategori_konsumsi"]').forEach(function(cb) {
                    cb.checked = kArr.indexOf(cb.value) > -1;
                });
            }

            var konsumsiVal = bridge.getAttribute('data-konsumsi') || '';
            var selKonsumsi = document.querySelector('select[name="tempat_konsumsi"]');
            if (selKonsumsi && konsumsiVal) selKonsumsi.value = konsumsiVal;

            var unitVal = bridge.getAttribute('data-unit') || '1';
            var inpUnit = document.getElementById('book_jumlah_unit');
            if (inpUnit) inpUnit.value = unitVal;

            var butuhHunian = bridge.getAttribute('data-butuh-hunian') === '1';
            var cbButuhHunian = document.getElementById('check_butuh_hunian');
            if (cbButuhHunian && butuhHunian) {
                cbButuhHunian.checked = true;
                window.toggleHunianExtraBox(true);
                var hRoom = bridge.getAttribute('data-hunian-room') || '';
                var selHRoom = document.querySelector('select[name="hunian_ruangan_id"]');
                if (selHRoom && hRoom) selHRoom.value = hRoom;
                var inpHKamar = document.querySelector('input[name="hunian_jumlah_kamar"]');
                if (inpHKamar) inpHKamar.value = bridge.getAttribute('data-hunian-kamar') || '1';
            }
            var penVal = bridge.getAttribute('data-hunian-penghuni') || '1';
            var penD = document.getElementById('book_hunian_penghuni_direct');
            var penE = document.getElementById('book_hunian_penghuni_extra');
            if (penD) penD.value = penVal;
            if (penE) penE.value = penVal;

            if (bridge.getAttribute('data-is-draft') === '1') {
                var dStart = bridge.getAttribute('data-tanggal-mulai') || '';
                var dEnd = bridge.getAttribute('data-tanggal-selesai') || '';
                var inpStart = document.getElementById('book_tanggal_mulai');
                var inpEnd = document.getElementById('book_tanggal_selesai');
                if (inpStart && dStart) {
                    inpStart.value = dStart;
                    snapTo5Minutes(inpStart);
                }
                if (inpEnd && dEnd) {
                    inpEnd.value = dEnd;
                    snapTo5Minutes(inpEnd);
                }
                if (inpStart && inpStart.value && inpEnd) {
                    inpEnd.min = inpStart.value;
                }
                syncMisaDateBounds();
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initBookingForm);
    } else {
        initBookingForm();
    }
})();
