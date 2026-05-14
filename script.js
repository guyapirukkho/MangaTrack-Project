/**
 * MangaTrack Pro — Interactive Scripts (Cleaned & Fixed Version)
 */

// ─── DOM Elements ──────────────────────────
const menuToggle = document.getElementById('menuToggle');
const navLinks = document.getElementById('navLinks');
const navbar = document.getElementById('navbar');

// ─── UI & Navbar Effects ───────────────────
menuToggle.addEventListener('click', () => {
    menuToggle.classList.toggle('active');
    navLinks.classList.toggle('active');
});

navLinks.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
        menuToggle.classList.remove('active');
        navLinks.classList.remove('active');
    });
});

document.addEventListener('click', (e) => {
    const isClickInsideNav = menuToggle.contains(e.target) || navLinks.contains(e.target);
    if (!isClickInsideNav && navLinks.classList.contains('active')) {
        menuToggle.classList.remove('active');
        navLinks.classList.remove('active');
    }
});

window.addEventListener('scroll', () => {
    if (window.scrollY > 50) {
        navbar.style.background = 'rgba(10, 14, 26, 0.95)';
        navbar.style.borderBottomColor = 'rgba(255, 255, 255, 0.1)';
    } else {
        navbar.style.background = 'rgba(10, 14, 26, 0.85)';
        navbar.style.borderBottomColor = 'rgba(255, 255, 255, 0.06)';
    }
});

// Smooth Scroll
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        const href = this.getAttribute('href');
        if (href === '#') return;
        e.preventDefault();
        const target = document.querySelector(href);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    });
});

// Intersection Observer (Scroll Animation)
const observerOptions = { threshold: 0.1, rootMargin: '0px 0px -50px 0px' };
const scrollObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.opacity = '1';
            entry.target.style.transform = 'translateY(0)';
            scrollObserver.unobserve(entry.target);
        }
    });
}, observerOptions);

document.querySelectorAll('.glass-card').forEach(card => {
    card.style.opacity = '0';
    card.style.transform = 'translateY(30px)';
    card.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
    scrollObserver.observe(card);
});


// ═══════════════════════════════════════════════
// AUTHENTICATION SYSTEM
// ═══════════════════════════════════════════════
const authModal = document.getElementById('authModal');
const navLoginBtn = document.getElementById('navLoginBtn');
const navRegisterBtn = document.getElementById('navRegisterBtn');
const closeModalBtn = document.getElementById('closeModalBtn');
const tabLogin = document.getElementById('tabLogin');
const tabRegister = document.getElementById('tabRegister');
const loginForm = document.getElementById('loginForm');
const registerForm = document.getElementById('registerForm');
const authMessage = document.getElementById('authMessage');
const authButtons = document.querySelectorAll('.auth-buttons');
const navUserProfile = document.getElementById('navUserProfile');
const displayUsername = document.getElementById('displayUsername');
const navLogoutBtn = document.getElementById('navLogoutBtn');

// Auto-detect API Base URL based on current host
const API_BASE = window.location.origin;

function openModal(isLogin = true) {
    authModal.classList.remove('hidden');
    switchTab(isLogin);
    authMessage.classList.add('hidden');
}

function closeModal() {
    const token = localStorage.getItem('mangaToken');
    if (!token) return; // Prevent closing if not logged in
    authModal.classList.add('hidden');
}

navLoginBtn.addEventListener('click', (e) => { e.preventDefault(); openModal(true); });
navRegisterBtn.addEventListener('click', (e) => { e.preventDefault(); openModal(false); });
closeModalBtn.addEventListener('click', closeModal);

function switchTab(isLogin) {
    if (isLogin) {
        tabLogin.classList.add('active');
        tabRegister.classList.remove('active');
        loginForm.classList.remove('hidden');
        registerForm.classList.add('hidden');
        document.querySelector('.auth-header h2').innerText = "เข้าสู่ระบบ";
    } else {
        tabRegister.classList.add('active');
        tabLogin.classList.remove('active');
        registerForm.classList.remove('hidden');
        loginForm.classList.add('hidden');
        document.querySelector('.auth-header h2').innerText = "สมัครสมาชิก";
    }
    authMessage.classList.add('hidden');
}

tabLogin.addEventListener('click', () => switchTab(true));
tabRegister.addEventListener('click', () => switchTab(false));

function showMessage(text, isError) {
    authMessage.innerText = text;
    authMessage.className = `auth-message ${isError ? 'msg-error' : 'msg-success'}`;
    authMessage.classList.remove('hidden');
}

// Register API
registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const username = document.getElementById('regUsername').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;
    const btn = document.getElementById('regSubmitBtn');

    btn.innerText = "กำลังดำเนินการ...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API_BASE}/api/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password })
        });

        const data = await res.json();
        if (res.ok) {
            showMessage("สมัครสมาชิกสำเร็จ! กรุณาเข้าสู่ระบบ", false);
            setTimeout(() => switchTab(true), 2000);
        } else {
            showMessage(data.detail || "เกิดข้อผิดพลาดในการสมัคร", true);
        }
    } catch (error) {
        showMessage("ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์ได้", true);
    } finally {
        btn.innerText = "สมัครสมาชิก";
        btn.disabled = false;
    }
});

// Login API
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;
    const btn = document.getElementById('loginSubmitBtn');

    btn.innerText = "กำลังตรวจสอบ...";
    btn.disabled = true;

    try {
        const res = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });

        const data = await res.json();

        if (res.ok) {
            showMessage("เข้าสู่ระบบสำเร็จ!", false);
            const usernameStr = email.split('@')[0];
            localStorage.setItem('mangaToken', data.token);
            localStorage.setItem('mangaUser', usernameStr);
            localStorage.setItem('mangaEmail', email);

            setTimeout(async () => {
                closeModal();
                checkAuthStatus();
                await loadSyncDataFromServer();
            }, 1000);
        } else {
            showMessage(data.detail || "อีเมลหรือรหัสผ่านไม่ถูกต้อง", true);
        }
    } catch (error) {
        showMessage("ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์ได้", true);
    } finally {
        btn.innerText = "เข้าสู่ระบบ";
        btn.disabled = false;
    }
});

function checkAuthStatus() {
    const token = localStorage.getItem('mangaToken');
    const user = localStorage.getItem('mangaUser');
    const mainContent = document.querySelector('main');
    const navbar = document.getElementById('navbar');
    const footer = document.getElementById('footer');
    const menuItems = document.querySelectorAll('#navLinks li:not(.auth-buttons):not(.user-profile)');

    if (token && user) {
        authButtons.forEach(btn => btn.classList.add('hidden'));
        navUserProfile.classList.remove('hidden');
        displayUsername.innerText = user;
        if (mainContent) mainContent.style.display = 'block';
        if (navbar) navbar.style.display = '';
        if (footer) footer.style.display = '';
        if (closeModalBtn) closeModalBtn.style.display = 'block';
        menuItems.forEach(item => item.style.display = 'block');
    } else {
        authButtons.forEach(btn => btn.classList.remove('hidden'));
        navUserProfile.classList.add('hidden');
        if (mainContent) mainContent.style.display = 'none';
        if (navbar) navbar.style.display = 'none';
        if (footer) footer.style.display = 'none';
        if (closeModalBtn) closeModalBtn.style.display = 'none';
        menuItems.forEach(item => item.style.display = 'none');
        openModal(true);
    }
}

navLogoutBtn?.addEventListener('click', async (e) => {
    e.preventDefault();
    const email = localStorage.getItem('mangaEmail');
    if (email) {
        try {
            await fetch(`${API_BASE}/api/auth/logout`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email })
            });
        } catch (err) { }
    }
    localStorage.removeItem('mangaToken');
    localStorage.removeItem('mangaUser');
    localStorage.removeItem('mangaEmail');
    
    // Clear local data for next user
    localStorage.removeItem('trackedMangaList');
    localStorage.removeItem('mangaReadingIds');
    localStorage.removeItem('chaptersReadCount');
    localStorage.removeItem('newAlertsCount');
    mangaReadingIds = [];
    chaptersReadCount = 0;
    newAlertsCount = 0;

    checkAuthStatus();
});

checkAuthStatus();


// ═══════════════════════════════════════════════
// DATA FETCHING: Popular Manga & Updates
// ═══════════════════════════════════════════════

async function fetchPopularManga() {
    const gridContainer = document.getElementById('mangaGridContainer');
    if (!gridContainer) return;

    try {
        // ใช้ corsproxy.io เพื่อฝ่าด่าน CORS
        const targetUrl = encodeURIComponent('https://api.mangadex.org/manga?limit=6&includes[]=cover_art&order[followedCount]=desc&contentRating[]=safe');
        const res = await fetch(`https://corsproxy.io/?${targetUrl}`);

        if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);

        const data = await res.json();
        gridContainer.innerHTML = '';

        if (data.data && data.data.length > 0) {
            data.data.forEach(manga => {
                const title = manga.attributes.title.en || manga.attributes.title['ja-ro'] || Object.values(manga.attributes.title)[0] || "Unknown Title";
                const coverRel = manga.relationships.find(rel => rel.type === 'cover_art');
                const coverFileName = coverRel?.attributes?.fileName || null;


                // จุดแก้ไข: แอบดึงรูปผ่าน Proxy เพื่อแก้ปัญหาป้ายโฆษณา MangaDex และ Hotlinking
                const coverUrl = coverFileName
                    ? `https://uploads.mangadex.org/covers/${manga.id}/${coverFileName}.256.jpg`
                    : 'https://via.placeholder.com/256x360?text=No+Image';

                console.log("coverUrl =", coverUrl);

                const readUrl = `https://mangadex.org/title/${manga.id}`;

                // จุดแก้ไข 2: เปลี่ยน div background-image เป็นแท็ก <img> เพื่อบังคับโชว์รูป
                const mangaCardHTML = `
                <article class="glass-card manga-card">
                    <img src="${coverUrl}" alt="Cover" style="width: 100%; height: 250px; object-fit: cover; border-radius: 12px 12px 0 0; display: block;">
                    <div class="manga-info" style="padding: 15px;">
                        <h3 style="font-size: 1.1rem; margin-bottom: 10px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: white;">${title}</h3>
                        <a href="${readUrl}" target="_blank" class="btn btn-primary track-manga-read" data-manga-id="${manga.id}" style="display: block; text-align: center; text-decoration: none;">เข้าไปอ่านเลย</a>
                    </div>
                </article>
                `;
                gridContainer.insertAdjacentHTML('beforeend', mangaCardHTML);
            });
        }
    } catch (err) {
        gridContainer.innerHTML = `<p style="color: #ef4444; grid-column: 1/-1; text-align: center;">ไม่สามารถดึงข้อมูลจาก MangaDex ได้ (${err.message})</p>`;
    }
}

async function fetchRecentUpdates() {
    const listContainer = document.getElementById('recentUpdatesList');
    if (!listContainer) return;

    try {
        // ใช้ corsproxy.io ตัวใหม่ที่เสถียร
        const targetUrl = encodeURIComponent('https://api.mangadex.org/chapter?limit=5&translatedLanguage[]=th&translatedLanguage[]=en&order[readableAt]=desc&includes[]=manga');
        const proxyUrl = `https://corsproxy.io/?${targetUrl}`;

        const res = await fetch(proxyUrl);
        const data = await res.json();

        if (data.data && data.data.length > 0) {
            listContainer.innerHTML = '';
            data.data.forEach(item => {
                const chapterNum = item.attributes.chapter || "One-Shot";
                const mangaRel = item.relationships.find(rel => rel.type === 'manga');
                let title = "Unknown Title";

                if (mangaRel?.attributes?.title) {
                    title = mangaRel.attributes.title.en || mangaRel.attributes.title['ja-ro'] || Object.values(mangaRel.attributes.title)[0] || title;
                }

                const readUrl = `https://mangadex.org/chapter/${item.id}`;

                listContainer.innerHTML += `
                    <li class="update-item">
                        <a href="${readUrl}" target="_blank" style="color: #fff; text-decoration: none; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 70%;" class="update-title hover-blue track-chapter-read" data-manga-id="${item.id}">
                            ${title}
                        </a>
                        <a href="${readUrl}" target="_blank" class="badge badge-new track-chapter-read" data-manga-id="${item.id}" style="text-decoration: none; flex-shrink: 0;">
                            ตอนที่ ${chapterNum}
                        </a>
                    </li>
                `;
            });
        }
    } catch (error) {
        console.error("Error fetching updates:", error);
        listContainer.innerHTML = '<li class="update-item"><span style="color: #ef4444;">โหลดอัปเดตไม่สำเร็จ</span></li>';
    }
}


// ═══════════════════════════════════════════════
// SEARCH & SUBSCRIBE SYSTEM (อัปเดตแก้ CORS และรูปปกแล้ว)
// ═══════════════════════════════════════════════

const searchForm = document.getElementById('searchForm');
const searchInput = document.getElementById('searchInput');
const searchResultsContainer = document.getElementById('searchResultsContainer');
const searchBtn = document.getElementById('searchBtn');

// ใช้ if ครอบไว้ ป้องกัน Error กรณีหน้าเว็บหา Form ไม่เจอ
if (searchForm) {
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const query = searchInput.value.trim();
        if (!query) return;

        searchBtn.innerText = "กำลังค้นหา...";

        try {
            // 1. ใช้ corsproxy.io เพื่อดึงข้อมูลค้นหาทะลุบล็อก
            const targetUrl = encodeURIComponent(`https://api.mangadex.org/manga?title=${encodeURIComponent(query)}&limit=6&includes[]=cover_art&order[relevance]=desc`);
            const res = await fetch(`https://corsproxy.io/?${targetUrl}`);
            const data = await res.json();

            searchResultsContainer.innerHTML = '<h3 style="grid-column: 1/-1; margin-bottom: 10px; color: #3b82f6;">ผลการค้นหา:</h3>';
            searchResultsContainer.classList.remove('hidden');

            if (data.data.length === 0) {
                searchResultsContainer.innerHTML += '<p style="grid-column: 1/-1; color: rgba(255,255,255,0.7);">ไม่พบมังงะที่คุณค้นหา</p>';
                return;
            }

            data.data.forEach(manga => {
                const title = manga.attributes.title.en || manga.attributes.title['ja-ro'] || Object.values(manga.attributes.title)[0] || "Unknown Title";
                const status = manga.attributes.status ? manga.attributes.status.toUpperCase() : "ONGOING";

                const coverRel = manga.relationships.find(rel => rel.type === 'cover_art');
                const coverFileName = coverRel?.attributes?.fileName || null;

                // จุดแก้ไข: แอบดึงรูปผ่าน Proxy แก้ปัญหาป้าย MangaDex แปะทับรูปปก
                // จุดแก้ไข 1: เติม https://corsproxy.io/? นำหน้าลิงก์รูป
                const coverUrl = coverFileName
                    ? `https://uploads.mangadex.org/covers/${manga.id}/${coverFileName}.256.jpg`
                    : 'https://via.placeholder.com/256x360?text=No+Image';

                console.log("coverUrl =", coverUrl);

                const safeTitle = title.replace(/'/g, "\\'");

                // จุดแก้ไข 2: เปลี่ยน div background-image เป็นแท็ก <img>
                const cardHTML = `
                    <article class="glass-card manga-card" style="position: relative;">
                        <span class="chapter-tag" style="position: absolute; top: 10px; left: 10px; z-index: 2;">${status}</span>
                        <img src="${coverUrl}" alt="Cover" style="width: 100%; height: 250px; object-fit: cover; border-radius: 12px 12px 0 0; display: block;">
                        <div class="manga-info" style="padding: 15px;">
                            <h3 class="manga-title" style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: white;">${title}</h3>
                            <button onclick="subscribeManga('${manga.id}', '${safeTitle}', '${coverUrl}')" class="btn btn-outline" style="width: 100%; margin-top: 10px; border-radius: 12px; padding: 10px;">
                                ติดตามเรื่องนี้
                            </button>
                        </div>
                    </article>
                `;
                searchResultsContainer.insertAdjacentHTML('beforeend', cardHTML);
            });
        } catch (error) {
            console.error("Search error:", error);
            searchResultsContainer.innerHTML = '<p style="grid-column: 1/-1; color: #ef4444;">เกิดข้อผิดพลาดในการเชื่อมต่อ API</p>';
        } finally {
            searchBtn.innerText = "ค้นหา";
        }
    });
}

// ─── ฟังก์ชันจัดการการติดตามมังงะ ───
window.subscribeManga = async function (id, title, coverUrl) {
    let tracked = JSON.parse(localStorage.getItem('trackedMangaList')) || [];

    if (tracked.find(m => m.id === id)) {
        alert(`คุณได้ติดตามเรื่อง ${title} ไปแล้วครับ!`);
        return;
    }

    const safeTitle = title.replace(/'/g, "\\'");
    tracked.push({ id, title: safeTitle, coverUrl, addedAt: new Date().toISOString() });
    localStorage.setItem('trackedMangaList', JSON.stringify(tracked));
    saveSyncDataToServer();

    const email = localStorage.getItem('mangaEmail');
    try {
        await fetch(`${API_BASE}/api/subscribe`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ manga_name: title, email: email })
        });
    } catch (err) {
        console.error("Failed to sync subscription to backend:", err);
    }

    alert(`ติดตาม ${title} สำเร็จ! ข้อมูลไปขึ้นที่แดชบอร์ดแล้วครับ`);
    updateDashboardUI();
};

async function updateDashboardUI() {
    let tracked = JSON.parse(localStorage.getItem('trackedMangaList')) || [];

    const statTotal = document.getElementById('statTotalTracked');
    if (statTotal) statTotal.innerText = tracked.length;

    const listContainer = document.getElementById('dashboardTrackedList');
    if (!listContainer) return;

    if (tracked.length === 0) {
        listContainer.innerHTML = '<li class="update-item"><span style="color: rgba(255,255,255,0.5);">ยังไม่ได้ติดตามมังงะเรื่องใดเลย ค้นหาแล้วกดติดตามด้านบนได้เลย!</span></li>';
        return;
    }

    listContainer.innerHTML = '<li class="update-item"><span style="color: rgba(255,255,255,0.5);">กำลังโหลดข้อมูล...</span></li>';
    const recentTracked = tracked.slice().reverse().slice(0, 20);
    
    // Fetch latest chapters for the tracked manga
    let chapterMap = {};
    try {
        const fetchPromises = recentTracked.map(async (m) => {
            const targetUrl = encodeURIComponent(`https://api.mangadex.org/manga/${m.id}/feed?limit=1&translatedLanguage[]=th&translatedLanguage[]=en&order[readableAt]=desc`);
            const proxyUrl = `https://corsproxy.io/?${targetUrl}`;
            try {
                const res = await fetch(proxyUrl);
                const data = await res.json();
                if (data && data.data && data.data.length > 0) {
                    const item = data.data[0];
                    chapterMap[m.id] = {
                        chapterNum: item.attributes.chapter || "One-Shot",
                        id: item.id
                    };
                }
            } catch (e) {
                console.error("Error fetching feed for manga", m.id, e);
            }
        });
        await Promise.all(fetchPromises);
    } catch (err) {
        console.error("Failed to fetch latest chapters for tracked manga:", err);
    }

    listContainer.innerHTML = '';
    recentTracked.forEach(m => {
        const readUrl = `https://mangadex.org/title/${m.id}`;
        const safeTitle = m.title.replace(/'/g, "\\'");
        
        const latestChap = chapterMap[m.id];
        let chapterHtml = '';
        if (latestChap) {
            const chapReadUrl = `https://mangadex.org/chapter/${latestChap.id}`;
            chapterHtml = `<a href="${chapReadUrl}" target="_blank" class="badge badge-new track-chapter-read" data-manga-id="${m.id}" style="text-decoration: none; margin-right: 8px;">ตอนที่ ${latestChap.chapterNum}</a>`;
        }

        listContainer.innerHTML += `
            <li class="update-item">
                <div style="display: flex; align-items: center; gap: 15px; overflow: hidden; flex: 1;">
                    <img src="${m.coverUrl}" style="width: 35px; height: 50px; border-radius: 6px; object-fit: cover; box-shadow: 0 4px 10px rgba(0,0,0,0.5);">
                    <a href="${readUrl}" target="_blank" style="color: #fff; text-decoration: none; font-weight: 600; font-size: 1rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 200px;" class="update-title hover-blue track-manga-read" data-manga-id="${m.id}">${m.title}</a>
                </div>
                <div style="display: flex; gap: 8px; flex-shrink: 0; align-items: center;">
                    ${chapterHtml}
                    <button onclick="unsubscribeManga('${m.id}', '${safeTitle}')" class="badge" style="background: rgba(239,68,68,0.15); color: #ef4444; border: 1px solid rgba(239,68,68,0.3); cursor: pointer; padding: 6px 12px;">ลบ</button>
                </div>
            </li>
        `;
    });

    const lastUpdatedText = document.getElementById('lastUpdatedText');
    if (lastUpdatedText) {
        const now = new Date();
        lastUpdatedText.innerText = `อัปเดตข้อมูลล่าสุดเมื่อ: ${now.toLocaleTimeString('th-TH')} น.`;
    }
}

window.unsubscribeManga = function (id, title) {
    if (confirm(`คุณแน่ใจหรือไม่ว่าต้องการเลิกติดตามเรื่อง "${title}" ?`)) {
        let tracked = JSON.parse(localStorage.getItem('trackedMangaList')) || [];
        tracked = tracked.filter(m => m.id !== id);
        localStorage.setItem('trackedMangaList', JSON.stringify(tracked));
        saveSyncDataToServer();
        updateDashboardUI();
    }
};

// ═══════════════════════════════════════════════
// WEBSOCKET (REAL-TIME UPDATES)
// ═══════════════════════════════════════════════
function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    const socket = new WebSocket(wsUrl);

    socket.onopen = () => {
        console.log("[WS] Connected successfully!");
        const dot = document.querySelector('.live-dot');
        if (dot) dot.style.background = '#10b981';
    };

    socket.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === 'push') {
                const mangaName = data.manga_name || (data.data && data.data.manga_name);
                const chapter = data.chapter || (data.data && data.data.chapter);
                
                const tracked = JSON.parse(localStorage.getItem('trackedMangaList')) || [];
                const isTracked = tracked.some(m => m.title === mangaName || m.title.replace(/'/g, "\\'") === mangaName);
                
                if (isTracked) {
                    const badge = document.getElementById('newAlertBadge');
                    if (badge) {
                        badge.innerText = `มีตอนใหม่ของ ${mangaName} (ตอนที่ ${chapter})`;
                        badge.classList.remove('hidden');
                        
                        let newAlerts = parseInt(localStorage.getItem('newAlertsCount') || '0');
                        newAlerts++;
                        localStorage.setItem('newAlertsCount', newAlerts);
                        updateExtraStats();
                        saveSyncDataToServer();
                        
                        setTimeout(() => badge.classList.add('hidden'), 5000);
                    }
                }
                fetchRecentUpdates();
            }
        } catch (e) {
            console.error("Invalid WebSocket message:", e);
        }
    };

    socket.onclose = () => {
        console.log("[WS] Disconnected, retrying...");
        const dot = document.querySelector('.live-dot');
        if (dot) dot.style.background = '#ef4444';
        setTimeout(connectWebSocket, 5000);
    };
}


// ─── CLOUD SYNC FUNCTIONS ───────────────────────────
async function saveSyncDataToServer() {
    const email = localStorage.getItem('mangaEmail');
    if (!email) return;

    const syncData = {
        trackedMangaList: JSON.parse(localStorage.getItem('trackedMangaList')) || [],
        mangaReadingIds: JSON.parse(localStorage.getItem('mangaReadingIds')) || [],
        chaptersReadCount: parseInt(localStorage.getItem('chaptersReadCount') || '0'),
        newAlertsCount: parseInt(localStorage.getItem('newAlertsCount') || '0')
    };

    try {
        await fetch(`${API_BASE}/api/sync/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email, sync_data: syncData })
        });
    } catch (err) {
        console.error("Failed to sync data to server:", err);
    }
}

async function loadSyncDataFromServer() {
    const email = localStorage.getItem('mangaEmail');
    if (!email) return;

    try {
        const res = await fetch(`${API_BASE}/api/sync/load`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email })
        });
        const data = await res.json();
        if (data && data.sync_data && Object.keys(data.sync_data).length > 0) {
            const sd = data.sync_data;
            if (sd.trackedMangaList) localStorage.setItem('trackedMangaList', JSON.stringify(sd.trackedMangaList));
            if (sd.mangaReadingIds) localStorage.setItem('mangaReadingIds', JSON.stringify(sd.mangaReadingIds));
            if (sd.chaptersReadCount !== undefined) localStorage.setItem('chaptersReadCount', sd.chaptersReadCount);
            if (sd.newAlertsCount !== undefined) localStorage.setItem('newAlertsCount', sd.newAlertsCount);
            
            mangaReadingIds = JSON.parse(localStorage.getItem('mangaReadingIds')) || [];
            chaptersReadCount = parseInt(localStorage.getItem('chaptersReadCount') || '0');
            newAlertsCount = parseInt(localStorage.getItem('newAlertsCount') || '0');
            
            updateExtraStats();
            updateDashboardUI();
        }
    } catch (err) {
        console.error("Failed to load sync data from server:", err);
    }
}

// ─── EXTRA STATS TRACKING ───
let mangaReadingIds = JSON.parse(localStorage.getItem('mangaReadingIds')) || [];
let chaptersReadCount = parseInt(localStorage.getItem('chaptersReadCount') || '0');
let newAlertsCount = parseInt(localStorage.getItem('newAlertsCount') || '0');

function updateExtraStats() {
    const elReading = document.getElementById('statReading');
    const elChapters = document.getElementById('statReadChapters');
    const elAlerts = document.getElementById('statNewAlerts');
    
    if (elReading) elReading.innerText = mangaReadingIds.length;
    if (elChapters) elChapters.innerText = chaptersReadCount;
    if (elAlerts) elAlerts.innerText = newAlertsCount;
}

document.addEventListener('click', (e) => {
    const mangaLink = e.target.closest('.track-manga-read');
    if (mangaLink) {
        const id = mangaLink.getAttribute('data-manga-id');
        if (id && !mangaReadingIds.includes(id)) {
            mangaReadingIds.push(id);
            localStorage.setItem('mangaReadingIds', JSON.stringify(mangaReadingIds));
            saveSyncDataToServer();
        }
        updateExtraStats();
    }
    
    const chapterLink = e.target.closest('.track-chapter-read');
    if (chapterLink) {
        const id = chapterLink.getAttribute('data-manga-id');
        if (id && !mangaReadingIds.includes(id)) {
            mangaReadingIds.push(id);
            localStorage.setItem('mangaReadingIds', JSON.stringify(mangaReadingIds));
        }
        chaptersReadCount++;
        localStorage.setItem('chaptersReadCount', chaptersReadCount);
        
        if (newAlertsCount > 0) {
            newAlertsCount = 0;
            localStorage.setItem('newAlertsCount', newAlertsCount);
        }
        updateExtraStats();
        saveSyncDataToServer();
    }
});

// ─── INITIALIZATION ────────────────────────────
document.head.insertAdjacentHTML("beforeend", `<style>.hover-blue:hover{color: #3b82f6 !important;}</style>`);
document.addEventListener('DOMContentLoaded', () => {
    loadSyncDataFromServer();
    fetchPopularManga();
    updateDashboardUI();
    fetchRecentUpdates();
    updateExtraStats();
    connectWebSocket();

    const btnClearReading = document.getElementById('btnClearReading');
    if (btnClearReading) btnClearReading.addEventListener('click', () => {
        mangaReadingIds = [];
        localStorage.setItem('mangaReadingIds', JSON.stringify([]));
        updateExtraStats();
        saveSyncDataToServer();
    });

    const btnClearChapters = document.getElementById('btnClearChapters');
    if (btnClearChapters) btnClearChapters.addEventListener('click', () => {
        chaptersReadCount = 0;
        localStorage.setItem('chaptersReadCount', 0);
        updateExtraStats();
        saveSyncDataToServer();
    });

    const btnClearAlerts = document.getElementById('btnClearAlerts');
    if (btnClearAlerts) btnClearAlerts.addEventListener('click', () => {
        newAlertsCount = 0;
        localStorage.setItem('newAlertsCount', 0);
        updateExtraStats();
        saveSyncDataToServer();
    });
});