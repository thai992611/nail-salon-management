'use strict';
const $ = id => document.getElementById(id),
    yen = n => new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY' }).format(n);
const localDate = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}` };
const dialog = $('editor'),
    form = $('bookingForm');
let editId = null,
    staff = [];
async function api(url, options) { const r = await fetch(url, options); const j = await r.json(); if (!r.ok) throw Error(j.error || '通信エラー'); return j }

function el(tag, text, cls) { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e }
async function refresh() {
    try {
        $('notice').textContent = '';
        const month = $('month').value;
        if (!month) return;
        const q = new URLSearchParams({ month, staff: $('staffFilter').value, status: $('statusFilter').value });
        const [m, rows] = await Promise.all([api('/api/metrics?month=' + month), api('/api/bookings?' + q)]);
        $('revenue').textContent = yen(m.revenue);
        $('bookings').textContent = m.bookings + ' 件';
        $('completed').textContent = m.completed + ' 件';
        $('average').textContent = yen(m.average);
        $('today').textContent = '対象月内の本日予約：' + m.today + ' 件';
        const bars = $('bars');
        bars.replaceChildren();
        const max = Math.max(1, ...Object.values(m.staff_sales));
        for (const s of staff) {
            const v = m.staff_sales[s.name] || 0,
                row = el('div', undefined, 'barrow'),
                track = el('div', undefined, 'track'),
                fill = el('div', undefined, 'fill');
            fill.style.width = (100 * v / max) + '%';
            track.append(fill);
            row.append(el('span', s.name), track, el('span', yen(v)));
            bars.append(row)
        }
        const body = $('rows');
        body.replaceChildren();
        for (const b of rows) {
            const tr = el('tr');
            const jpDate = new Date(b.day + 'T00:00:00+09:00').toLocaleDateString('ja-JP', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    weekday: 'short',
    timeZone: 'Asia/Tokyo'
});

for (const v of [jpDate + ' ' + b.start + ' / ' + b.duration + '分', b.customer, b.staff_name, b.service, yen(b.price)]) {
    tr.append(el('td', v));
}
            const cell = el('td');
            cell.append(el('span', b.status, 'status ' + (b.status === '完了' ? 'done' : b.status === 'キャンセル' ? 'cancel' : '')));
            tr.append(cell);
            const op = el('td'),
                btn = el('button', '編集', 'secondary');
            btn.onclick = () => openEditor(b);
            op.append(btn);
            tr.append(op);
            body.append(tr)
        }
        if (!rows.length) {
            const tr = el('tr'),
                td = el('td', '対象の予約はありません。');
            td.colSpan = 7;
            tr.append(td);
            body.append(tr)
        }
    } catch (e) { $('notice').textContent = e.message }
}

function openEditor(b) {
    editId = b ? b.id : null;
    $('editorTitle').textContent = b ? '予約編集' : '新規予約';
    $('error').textContent = '';
    const values = b || { customer: '', staff_id: staff.length > 0 ? staff[0].id : "", day: $('month').value === localDate().slice(0, 7) ? localDate() : $('month').value + '-01', start: '10:00', duration: 60, service: 'ワンカラー', price: 4480, status: '予約済' };
    for (const k of['customer', 'staff_id', 'day', 'start', 'duration', 'service', 'price', 'status']) form.elements[k].value = values[k];
    dialog.showModal()
}
form.onsubmit = async e => {
    e.preventDefault();
    $('error').textContent = '';
    const d = Object.fromEntries(new FormData(form));
    for (const k of['staff_id', 'duration', 'price']) d[k] = Number(d[k]);
    const submit = form.querySelector('[type=submit]');
    submit.disabled = true;
    try {
        await api('/api/bookings' + (editId ? '/' + editId : ''), { method: editId ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
        dialog.close();
        $('month').value = d.day.slice(0, 7);
        await refresh()
    } catch (e) { $('error').textContent = e.message } finally { submit.disabled = false }
};
$('close').onclick = () => dialog.close();
$('new').onclick = () => openEditor();
for (const id of['month', 'staffFilter', 'statusFilter']) $(id).onchange = refresh;
(async() => {
    try {
        $('month').value = localDate().slice(0, 7);
        staff = await api('/api/staff');
        for (const s of staff) {
            for (const id of['staffFilter', 'staffEdit']) {
                const opt = el('option', s.name);
                opt.value = s.id;
                $(id).append(opt)
            }
        }
        await refresh()
    } catch (e) { $('notice').textContent = e.message }
})();
