// let currentFile = null;

// const fileInput = document.getElementById('file-input');
// const previewImg = document.getElementById('preview-image');
// const placeholder = document.getElementById('upload-placeholder');
// const resultPanel = document.getElementById('result-panel');
// const loader = document.getElementById('loader');

// // 1. Handle Image Selection
// fileInput.addEventListener('change', function(e) {
//     const file = e.target.files[0];
//     if (!file) return;
//     currentFile = file;

//     // Show Preview
//     const reader = new FileReader();
//     reader.onload = function(e) {
//         previewImg.src = e.target.result;
//         previewImg.style.display = 'block';
//         placeholder.style.display = 'none';
//     }
//     reader.readAsDataURL(file);

//     // Auto-Upload & Classify
//     classifyImage(file);
// });

// // 2. Send to Backend
// async function classifyImage(file) {
//     loader.style.display = 'block';
//     resultPanel.style.display = 'none';
//     previewImg.style.opacity = '0.5'; // Dim image while loading

//     const formData = new FormData();
//     formData.append('file', file);

//     try {
//         const res = await fetch('/predict', {
//             method: 'POST',
//             body: formData
//         });
//         const data = await res.json();

//         if (data.status === 'success') {
//             renderData(data);
//         } else {
//             alert("Error: " + (data.message || "Unknown error"));
//         }
//     } catch (err) {
//         console.error(err);
//         alert("Server Error");
//     } finally {
//         loader.style.display = 'none';
//         previewImg.style.opacity = '1';
//     }
// }

// // --- 3. Render the JSON Data ---
// function renderData(data) {
//     const info = data.data;
    
//     resultPanel.innerHTML = `
//         <div style="border-bottom: 1px solid #444; padding-bottom: 10px; margin-bottom: 20px; display:flex; justify-content:space-between; align-items:center;">
//             <h1 style="margin:0; font-size: 2.5rem;">${info.Name || data.prediction}</h1>
//             <span style="background:#333; padding:5px 10px; border-radius:15px; font-size:0.8rem;">${data.confidence} Match</span>
//         </div>

//         <div class="info-grid">
//             <div class="info-box">
//                 <div class="info-label"><i class="fas fa-dna"></i> Type</div>
//                 <div class="info-value">${info.Type ? info.Type[0] : 'N/A'}</div>
//             </div>
//             <div class="info-box">
//                 <div class="info-label"><i class="fas fa-utensils"></i> Diet</div>
//                 <div class="info-value">${info.Diet ? info.Diet[0] : 'N/A'}</div>
//             </div>
//             <div class="info-box">
//                 <div class="info-label"><i class="fas fa-map-marker-alt"></i> Location</div>
//                 <div class="info-value" style="font-size: 0.9rem;">${info.Location || 'N/A'}</div>
//             </div>
//             <div class="info-box">
//                 <div class="info-label"><i class="fas fa-hourglass-half"></i> Lifespan</div>
//                 <div class="info-value">${info.Lifespan || 'N/A'}</div>
//             </div>
//             <div class="info-box" style="grid-column: span 2;"> <div class="info-label"><i class="fas fa-heartbeat"></i> Status</div>
//                 <div class="info-value" style="color: ${getStatusColor(info.Status)}">${info.Status || 'N/A'}</div>
//             </div>
//         </div>

//         <div style="background: rgba(0,0,0,0.2); padding: 20px; border-radius: 10px; margin-top: 10px;">
//             <h3 style="font-size: 1.2rem; border-bottom: 1px solid #444; padding-bottom:5px;">Quick Facts</h3>
//             <ul style="margin-top: 10px; padding-left: 20px; line-height: 1.6; color: #ccc;">
//                  ${info.Facts ? info.Facts.map(f => `<li>${f}</li>`).join('') : '<li>No facts available</li>'}
//             </ul>
//         </div>

//         <!-- give the button a stable id so JS can find it reliably -->
//         <button id="tag-btn" class="btn" style="background: #2196F3; margin-top: 20px;" onclick="tagSighting('${info.Name || data.prediction}')">
//             <i class="fas fa-tag"></i> Tag This Sighting (GPS)
//         </button>
//     `;

//     resultPanel.style.display = 'block';
// }

// function getStatusColor(status) {
//     if (!status) return 'white';
//     if (status.includes('Endangered')) return '#ff5252'; // Red
//     if (status.includes('Vulnerable')) return '#ffab00'; // Orange
//     return '#4caf50'; // Green
// }

// // --- 4. TAG SIGHTING (Real Implementation) ---
// async function tagSighting(animalName) {
//     // stable lookup by id; fallback to any button inside resultPanel
//     let btn = document.getElementById('tag-btn');
//     if (!btn && resultPanel) btn = resultPanel.querySelector('button');

//     if (!btn) {
//         console.warn('Tag button not found.');
//     }

//     if (!currentFile) {
//         alert("No image selected!");
//         return;
//     }

//     // 1. Check for Geolocation support
//     if (!navigator.geolocation) {
//         alert("Geolocation is not supported by your browser.");
//         return;
//     }

//     if (btn) {
//         btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Getting Location...';
//         btn.disabled = true;
//     }

//     // 2. Get GPS Coordinates
//     navigator.geolocation.getCurrentPosition(async (position) => {
//         const lat = position.coords.latitude;
//         const lon = position.coords.longitude;

//         if (btn) btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';

//         const formData = new FormData();
//         formData.append('file', currentFile);
//         formData.append('animal_name', animalName);
//         formData.append('latitude', lat);
//         formData.append('longitude', lon);

//         try {
//             const res = await fetch('/tag_sighting', { // relative URL; change to full URL only if needed
//                 method: 'POST',
//                 body: formData,
//                 credentials: 'same-origin'
//             });
//             const data = await res.json();

//             if (res.ok) {
//                 alert("✅ Success! Sighting tagged.");
//                 if (btn) {
//                     btn.innerHTML = '<i class="fas fa-check"></i> Tagged Successfully';
//                     btn.style.backgroundColor = "#4caf50"; 
//                 }
//             } else {
//                 alert("Error: " + (data.error || 'Server error'));
//                 if (btn) resetTagButton(btn);
//             }
//         } catch (err) {
//             console.error(err);
//             alert("Failed to connect to server.");
//             if (btn) resetTagButton(btn);
//         }

//     }, async (error) => {
//         // --- GPS FAILED: FALLBACK MODE ---
//         console.warn("GPS denied/failed. Tagging without location.");
        
//         const formData = new FormData();
//         formData.append('file', currentFile);
//         formData.append('animal_name', animalName);
//         formData.append('latitude', '0.0'); 
//         formData.append('longitude', '0.0'); 

//         if (btn) btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving (No GPS)...';

//         try {
//             const res = await fetch('/tag_sighting', {
//                 method: 'POST',
//                 body: formData,
//                 credentials: 'same-origin'
//             });
//             const data = await res.json();

//             if (res.ok) {
//                 alert("✅ Tagged! (Location was unavailable)");
//                 if (btn) {
//                     btn.innerHTML = '<i class="fas fa-check"></i> Tagged';
//                     btn.style.backgroundColor = "#4caf50";
//                 }
//             } else {
//                 alert("Error: " + (data.error || 'Server error'));
//                 if (btn) resetTagButton(btn);
//             }
//         } catch (err) {
//             console.error(err);
//             alert("Server Error (Fallback)");
//             if (btn) resetTagButton(btn);
//         }
//     });
// }

// function resetTagButton(btn) {
//     btn.innerHTML = '<i class="fas fa-tag"></i> Tag This Sighting (GPS)';
//     btn.disabled = false;
// }


const fileInput = document.getElementById('file-input');
const previewImg = document.getElementById('preview-image');
const placeholder = document.getElementById('upload-placeholder');
const resultPanel = document.getElementById('result-panel');
const loader = document.getElementById('loader');

// GLOBAL VARIABLE to store the file
let currentFile = null;

// 1. Handle Image Selection
fileInput.addEventListener('change', function(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    // SAVE THE FILE TO THE GLOBAL VARIABLE
    currentFile = file;

    // Show Preview
    const reader = new FileReader();
    reader.onload = function(e) {
        previewImg.src = e.target.result;
        previewImg.style.display = 'block';
        placeholder.style.display = 'none';
    }
    reader.readAsDataURL(file);

    // Auto-Upload & Classify
    classifyImage(file);
});

// 2. Send to Backend
async function classifyImage(file) {
    loader.style.display = 'block';
    resultPanel.style.display = 'none';
    previewImg.style.opacity = '0.5'; // Dim image while loading

    const formData = new FormData();
    formData.append('file', file);

    try {
        // Use full URL for consistency
        const res = await fetch('http://127.0.0.1:8081/predict', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();

        if (data.status === 'success') {
            renderData(data);
        } else {
            alert("Error: " + (data.message || "Unknown error"));
        }
    } catch (err) {
        console.error(err);
        alert("Server Error");
    } finally {
        loader.style.display = 'none';
        previewImg.style.opacity = '1';
    }
}

// --- 3. Render the JSON Data ---
function renderData(data) {
    const info = data.data;
    
    resultPanel.innerHTML = `
        <div style="border-bottom: 1px solid #444; padding-bottom: 10px; margin-bottom: 20px; display:flex; justify-content:space-between; align-items:center;">
            <h1 style="margin:0; font-size: 2.5rem;">${info.Name || data.prediction}</h1>
            <span style="background:#333; padding:5px 10px; border-radius:15px; font-size:0.8rem;">${data.confidence} Match</span>
        </div>

        <div class="info-grid">
            <div class="info-box">
                <div class="info-label"><i class="fas fa-dna"></i> Type</div>
                <div class="info-value">${info.Type ? info.Type[0] : 'N/A'}</div>
            </div>
            <div class="info-box">
                <div class="info-label"><i class="fas fa-utensils"></i> Diet</div>
                <div class="info-value">${info.Diet ? info.Diet[0] : 'N/A'}</div>
            </div>
            <div class="info-box">
                <div class="info-label"><i class="fas fa-map-marker-alt"></i> Location</div>
                <div class="info-value" style="font-size: 0.9rem;">${info.Location || 'N/A'}</div>
            </div>
            <div class="info-box">
                <div class="info-label"><i class="fas fa-hourglass-half"></i> Lifespan</div>
                <div class="info-value">${info.Lifespan || 'N/A'}</div>
            </div>
            <div class="info-box" style="grid-column: span 2;"> <div class="info-label"><i class="fas fa-heartbeat"></i> Status</div>
                <div class="info-value" style="color: ${getStatusColor(info.Status)}">${info.Status || 'N/A'}</div>
            </div>
        </div>

        <div style="background: rgba(0,0,0,0.2); padding: 20px; border-radius: 10px; margin-top: 10px;">
            <h3 style="font-size: 1.2rem; border-bottom: 1px solid #444; padding-bottom:5px;">Quick Facts</h3>
            <ul style="margin-top: 10px; padding-left: 20px; line-height: 1.6; color: #ccc;">
                 ${info.Facts ? info.Facts.map(f => `<li>${f}</li>`).join('') : '<li>No facts available</li>'}
            </ul>
        </div>

        <button id="tag-btn" class="btn" style="background: #2196F3; margin-top: 20px;" onclick="tagSighting('${info.Name || data.prediction}')">
            <i class="fas fa-tag"></i> Tag This Sighting (GPS)
        </button>
    `;

    resultPanel.style.display = 'block';
}

function getStatusColor(status) {
    if (!status) return 'white';
    if (status.includes('Endangered')) return '#ff5252'; // Red
    if (status.includes('Vulnerable')) return '#ffab00'; // Orange
    return '#4caf50'; // Green
}

// --- 4. TAG SIGHTING (Real Implementation) ---
async function tagSighting(animalName) {
    const btn = document.querySelector('.tag-section button') || document.getElementById('tag-btn');
    
    if (!currentFile) {
        alert("No image selected!");
        return;
    }

    // 1. Check for Geolocation support
    if (!navigator.geolocation) {
        alert("Geolocation is not supported by your browser.");
        return;
    }

    if (btn) {
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Getting Location...';
        btn.disabled = true;
    }

    // 2. Get GPS Coordinates
    navigator.geolocation.getCurrentPosition(async (position) => {
        const lat = position.coords.latitude;
        const lon = position.coords.longitude;

        if (btn) btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';

        const formData = new FormData();
        formData.append('file', currentFile);
        formData.append('animal_name', animalName);
        formData.append('latitude', lat);
        formData.append('longitude', lon);

        try {
            // FIX: Use full URL
            const res = await fetch('http://127.0.0.1:8081/tag_sighting', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();

            if (res.ok) {
                alert("✅ Success! Sighting tagged.");
                if (btn) {
                    btn.innerHTML = '<i class="fas fa-check"></i> Tagged Successfully';
                    btn.style.backgroundColor = "#4caf50"; 
                }
            } else {
                alert("Error: " + data.error);
                if (btn) resetTagButton(btn);
            }
        } catch (err) {
            console.error(err);
            alert("Failed to connect to server.");
            if (btn) resetTagButton(btn);
        }

    }, async (error) => {
        // --- GPS FAILED: FALLBACK MODE ---
        console.warn("GPS denied/failed. Tagging without location.");
        
        const formData = new FormData();
        formData.append('file', currentFile);
        formData.append('animal_name', animalName);
        formData.append('latitude', '0.0'); 
        formData.append('longitude', '0.0'); 

        if (btn) btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving (No GPS)...';

        try {
            // FIX: Use full URL here too!
            const res = await fetch('http://127.0.0.1:8081/tag_sighting', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();

            if (res.ok) {
                alert("✅ Tagged! (Location was unavailable)");
                if (btn) {
                    btn.innerHTML = '<i class="fas fa-check"></i> Tagged';
                    btn.style.backgroundColor = "#4caf50";
                }
            } else {
                alert("Error: " + (data.error || 'Server error'));
                if (btn) resetTagButton(btn);
            }
        } catch (err) {
            console.error(err);
            alert("Server Error (Fallback)");
            if (btn) resetTagButton(btn);
        }
    });
}

function resetTagButton(btn) {
    btn.innerHTML = '<i class="fas fa-tag"></i> Tag This Sighting (GPS)';
    btn.disabled = false;
}