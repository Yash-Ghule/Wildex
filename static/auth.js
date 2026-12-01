async function login() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const errorEl = document.getElementById('error-msg');

    try {
        const res = await fetch('/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        const data = await res.json();
        
        if (res.ok) {
            window.location.href = (data.role === 'admin') ? '/admin-dashboard' : '/app';
        } else {
            errorEl.innerText = data.error;
            errorEl.style.display = 'block';
        }
    } catch (e) { console.error(e); }
}

async function register() {
    const username = document.getElementById('reg-username').value;
    const password = document.getElementById('reg-password').value;
    const errorEl = document.getElementById('reg-error-msg');

    try {
        const res = await fetch('/register', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        const data = await res.json();

        if (res.status === 201) {
            alert("Account Created! Please Login.");
            window.location.href = '/login-page';
        } else {
            errorEl.innerText = data.error;
            errorEl.style.display = 'block';
        }
    } catch (e) { console.error(e); }
}