// ============================================================
//  admin_reid.js
//  Drop this file in:  static/admin_reid.js
//  Add to admin.html:  <script src="/static/admin_reid.js"></script>
//
//  This file adds the "Compare" button to every UNVERIFIED
//  sighting row in the admin dashboard and handles the result
//  modal popup. It works alongside your existing admin JS —
//  no changes needed to app.js.
// ============================================================


// ── 1. INJECT COMPARE BUTTON INTO EACH SIGHTING ROW ─────────
//
// Call this function after your existing sightings table is
// rendered. Pass the sighting object from your existing loop.
//
// In your existing admin JS, find where you build table rows
// and add this call:
//
//   renderCompareButton(sighting.id, sighting.status, actionsCell)
//
// Where actionsCell is the <td> element for the Actions column.
//
// Example of where to add it in your existing admin render code:
//   const actionsCell = row.querySelector('td:last-child') or however you build it
//   renderCompareButton(s.id, s.status, actionsCell);

function renderCompareButton(sightingId, status, actionsContainer) {
    // Only show Compare for unverified sightings
    if (status !== 'unverified') return;

    const btn = document.createElement('button');
    btn.id        = `compare-btn-${sightingId}`;
    btn.className = 'compare-btn';
    btn.innerHTML = '🔍 Compare';
    btn.style.cssText = `
        display: block;
        margin-top: 6px;
        padding: 5px 10px;
        background: #7c3aed;
        color: white;
        border: none;
        border-radius: 6px;
        cursor: pointer;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.4px;
        transition: background 0.2s;
    `;
    btn.onmouseover = () => btn.style.background = '#5b21b6';
    btn.onmouseout  = () => btn.style.background = '#7c3aed';
    btn.onclick     = () => runCompare(sightingId, btn);

    actionsContainer.appendChild(btn);
}


// ── 2. CALL THE BACKEND COMPARE API ──────────────────────────

async function runCompare(sightingId, btn) {
    btn.innerHTML = '⏳ Comparing...';
    btn.disabled  = true;

    try {
        const res = await fetch(`/admin/compare/${sightingId}`, {
            method: 'POST',
            credentials: 'include',                      // ← ensures session cookie is sent
            headers: { 'Accept': 'application/json' }   // ← tells Flask we expect JSON back
        });

        // Guard: if response is not JSON (e.g. Flask returned a login redirect page)
        const contentType = res.headers.get('content-type') || '';
        if (!contentType.includes('application/json')) {
            if (res.status === 401 || res.redirected) {
                showReidModal({ error: 'Session expired. Please refresh the page and log in again.' });
            } else {
                showReidModal({ error: `Unexpected server response (status ${res.status}). Check console.` });
            }
            return;
        }

        const data = await res.json();

        if (!res.ok) {
            showReidModal({ error: data.error || 'Server error' });
        } else {
            showReidModal(data);
        }
    } catch (err) {
        console.error('[Re-ID]', err);
        showReidModal({ error: 'Could not connect to server.' });
    } finally {
        btn.innerHTML = '🔍 Compare';
        btn.disabled  = false;
    }
}


// ── 3. RESULT MODAL ───────────────────────────────────────────
//
// Shows a popup with the Re-ID result.
// The modal is created once and reused on every call.

function showReidModal(data) {
    // Create modal backdrop if it doesn't exist yet
    let backdrop = document.getElementById('reid-modal-backdrop');
    if (!backdrop) {
        backdrop = document.createElement('div');
        backdrop.id = 'reid-modal-backdrop';
        backdrop.style.cssText = `
            position: fixed; inset: 0;
            background: rgba(0,0,0,0.7);
            display: flex; align-items: center; justify-content: center;
            z-index: 9999;
        `;
        backdrop.onclick = (e) => {
            if (e.target === backdrop) closeReidModal();
        };
        document.body.appendChild(backdrop);
    }

    // Build modal content
    let bodyHtml = '';

    if (data.error) {
        // ── Error state ──
        bodyHtml = `
            <div style="text-align:center; padding: 10px 0;">
                <div style="font-size: 2.5rem;">⚠️</div>
                <p style="color:#f87171; margin-top:10px;">${data.error}</p>
            </div>`;
    } else if (data.is_known) {
        // ── Match found ──
        const pct = (data.match_score * 100).toFixed(1);
        bodyHtml = `
            <div style="text-align:center; padding: 10px 0 20px;">
                <div style="font-size: 3rem;">✅</div>
                <h3 style="color:#4ade80; margin: 10px 0 4px; font-size:1.3rem;">Known Individual</h3>
                <p style="font-size: 1.6rem; font-weight:700; color:#fff; margin: 6px 0;">
                    ${data.matched_id}
                </p>
                <p style="color:#a3a3a3; font-size: 0.9rem;">
                    Species: <strong style="color:#fff;">${capitalize(data.species)}</strong>
                </p>
            </div>
            <div style="background:#1f1f1f; border-radius:8px; padding: 14px 18px; margin-top:6px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
                    <span style="color:#a3a3a3; font-size:0.85rem;">Match Score</span>
                    <span style="color:#4ade80; font-weight:700;">${pct}%</span>
                </div>
                <div style="background:#333; border-radius:999px; height:8px; overflow:hidden;">
                    <div style="background:#4ade80; width:${pct}%; height:100%; border-radius:999px;"></div>
                </div>
            </div>
            ${buildScoreTable(data.all_scores, data.matched_id)}
        `;
    } else {
        // ── No match ──
        const pct = (data.match_score * 100).toFixed(1);
        bodyHtml = `
            <div style="text-align:center; padding: 10px 0 20px;">
                <div style="font-size: 3rem;">🆕</div>
                <h3 style="color:#fb923c; margin: 10px 0 4px; font-size:1.3rem;">New / Unknown Individual</h3>
                <p style="color:#a3a3a3; font-size:0.9rem;">
                    No match found in the gallery for
                    <strong style="color:#fff;">${capitalize(data.species)}</strong>.
                </p>
                <p style="color:#a3a3a3; font-size:0.85rem; margin-top:6px;">
                    Best similarity: <strong style="color:#fb923c;">${pct}%</strong>
                    &nbsp;(threshold: ${(data.threshold * 100).toFixed(0)}%)
                </p>
            </div>
            ${Object.keys(data.all_scores).length > 0
                ? buildScoreTable(data.all_scores, null)
                : `<p style="color:#555; text-align:center; font-size:0.85rem;">
                       No gallery entries found for this species yet.
                       <br>Add images to <code>Dataset/gallery/${data.species}/</code> and reload.
                   </p>`
            }
        `;
    }

    backdrop.innerHTML = `
        <div style="
            background: #141414;
            border: 1px solid #2a2a2a;
            border-radius: 14px;
            padding: 28px 30px;
            width: 420px;
            max-width: 92vw;
            max-height: 85vh;
            overflow-y: auto;
            position: relative;
            color: white;
            font-family: inherit;
        ">
            <button onclick="closeReidModal()" style="
                position:absolute; top:14px; right:16px;
                background:none; border:none; color:#888;
                font-size:1.3rem; cursor:pointer; line-height:1;
            ">✕</button>
            <h2 style="margin:0 0 18px; font-size:1.1rem; color:#7c3aed; letter-spacing:0.5px;">
                🔍 Individual Re-ID Result
            </h2>
            ${bodyHtml}
        </div>
    `;

    backdrop.style.display = 'flex';
}

function closeReidModal() {
    const backdrop = document.getElementById('reid-modal-backdrop');
    if (backdrop) backdrop.style.display = 'none';
}

// ── 4. HELPER: Scores breakdown table ────────────────────────

function buildScoreTable(allScores, bestId) {
    if (!allScores || Object.keys(allScores).length === 0) return '';

    const rows = Object.entries(allScores)
        .sort((a, b) => b[1] - a[1])
        .map(([id, score]) => {
            const pct      = (score * 100).toFixed(1);
            const isBest   = id === bestId;
            const barColor = isBest ? '#4ade80' : '#555';
            const txtColor = isBest ? '#4ade80' : '#aaa';
            return `
                <tr>
                    <td style="padding: 5px 8px; color:${txtColor}; font-size:0.82rem;">
                        ${isBest ? '★ ' : ''}${id}
                    </td>
                    <td style="padding: 5px 8px; width:80px;">
                        <div style="background:#2a2a2a; border-radius:999px; height:6px; overflow:hidden;">
                            <div style="background:${barColor}; width:${pct}%; height:100%; border-radius:999px;"></div>
                        </div>
                    </td>
                    <td style="padding: 5px 8px; color:${txtColor}; font-size:0.82rem; text-align:right;">
                        ${pct}%
                    </td>
                </tr>`;
        }).join('');

    return `
        <div style="margin-top:14px;">
            <p style="color:#666; font-size:0.78rem; margin-bottom:6px; letter-spacing:0.4px;">
                ALL GALLERY SCORES
            </p>
            <table style="width:100%; border-collapse:collapse;">
                ${rows}
            </table>
        </div>`;
}

// ── 5. UTILITY ────────────────────────────────────────────────

function capitalize(str) {
    if (!str) return '';
    return str.charAt(0).toUpperCase() + str.slice(1);
}


// ── 6. RELOAD GALLERY BUTTON (optional, add to admin panel) ──
//
// Call reloadGallery() from a "Reload Gallery" button in your
// admin panel whenever you add new animals to the gallery folder.

async function reloadGallery() {
    const confirmed = confirm(
        "This will delete the gallery cache and rebuild fingerprints " +
        "from scratch.\n\nThis may take a few minutes. Continue?"
    );
    if (!confirmed) return;

    try {
        const res  = await fetch('/admin/reload-gallery', {
            method: 'POST', credentials: 'same-origin'
        });
        const data = await res.json();

        if (res.ok) {
            let summary = `✅ Gallery reloaded!\n${data.total_animals} individual(s) across species:\n\n`;
            for (const [sp, ids] of Object.entries(data.species || {})) {
                summary += `• ${capitalize(sp)}: ${ids.join(', ')}\n`;
            }
            alert(summary);
        } else {
            alert('❌ Error: ' + (data.error || 'Unknown'));
        }
    } catch (err) {
        alert('❌ Could not connect to server.');
        console.error(err);
    }
}