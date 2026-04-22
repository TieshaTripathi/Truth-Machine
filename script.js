// --- 1. File Selection Display ---
// This shows the file name on the screen when you select it
document.getElementById('lock-input').addEventListener('change', function(e) {
    document.getElementById('lock-filename').innerHTML = e.target.files[0] ? "📄 " + e.target.files[0].name : '';
});

document.getElementById('verify-input').addEventListener('change', function(e) {
    document.getElementById('verify-filename').innerHTML = e.target.files[0] ? "📄 " + e.target.files[0].name : '';
});

// --- 2. The Lock Function ---
async function handleLock() {
    const fileInput = document.getElementById('lock-input');
    if (!fileInput.files[0]) return alert("Please select a file to lock!");

    const btn = document.getElementById('lock-btn');
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Mining Block...';

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    try {
        const response = await fetch('http://127.0.0.1:5000/upload', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        // FIXED: Looking for "Success" and using data.fingerprint
        if (data.status === "Success") {
            addToTable(fileInput.files[0].name, data.fingerprint, "Locked ✅");
            alert("✅ Successfully notarized on Blockchain!\n\nYour Hash: " + data.fingerprint);
            
        } else if (data.status === "Failed") {
            // This catches the "Already Notarized" error perfectly
            alert("⚠️ NOTICE: " + data.message);
            
        } else {
            // This catches the real AI Tamper rejections
            alert("❌ AI REJECTED: " + data.message);
        }
    } catch (e) {
        alert("Server connection error! Is Python running?");
    } finally {
        btn.innerHTML = 'Secure on Blockchain';
        fileInput.value = ''; // Reset the input
        document.getElementById('lock-filename').innerHTML = '';
    }
}

// --- 3. The Verify Function (NEW) ---
async function handleVerify() {
    const fileInput = document.getElementById('verify-input');
    if (!fileInput.files[0]) return alert("Please select a file to verify!");

    const btn = document.getElementById('verify-btn');
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Searching Ledger...';

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);

    try {
        const response = await fetch('http://127.0.0.1:5000/verify', {
            method: 'POST',
            body: formData
        });
        const data = await response.json();

        // Check if the response includes the VERIFIED tag
        if (data.status.includes("VERIFIED")) {
            alert("✅ AUTHENTIC!\n\n" + data.message + "\n\nHash: " + data.fingerprint);
        } else {
            alert("❌ FAKE / NOT FOUND!\n\n" + data.message);
        }
    } catch (e) {
        alert("Server connection error! Is Python running?");
    } finally {
        btn.innerHTML = 'Check Authenticity';
        fileInput.value = ''; // Reset the input
        document.getElementById('verify-filename').innerHTML = '';
    }
}

// --- 4. The Table Logic ---
function addToTable(name, hash, status) {
    const tableBody = document.getElementById('ledger-body');
    // FIXED: Making sure the hash shows up properly. Added a "title" so you can hover to see the full hash.
    const row = `
        <tr>
            <td>${name}</td>
            <td title="${hash}" style="cursor: pointer; color: var(--primary-blue);">
                <code>${hash.substring(0, 20)}...</code>
            </td>
            <td>${new Date().toLocaleTimeString()}</td>
            <td><span class="status-badge">${status}</span></td>
        </tr>
    `;
    tableBody.innerHTML = row + tableBody.innerHTML; // Adds new row to the top
}