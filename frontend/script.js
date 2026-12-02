'use strict';
const byId = id => document.getElementById(id);
const page = document.body.dataset.page;
const roleNames = {web:'Web Developer',frontend:'Frontend Developer',backend:'Backend Developer',fullstack:'Full Stack Developer',data:'Data Scientist',ml:'Machine Learning Engineer',ai:'AI Engineer',analyst:'Data Analyst',software:'Software Engineer',cloud:'Cloud Engineer',devops:'DevOps Engineer',cyber:'Cyber Security Analyst'};
function message(text) { byId('msg').textContent = text; }

// One API helper handles HTTP errors, expired sessions and malformed responses.
async function api(path, options = {}) {
    const response = await fetch(path, {...options, headers: {'X-Requested-With':'ResumeAnalyzer', ...options.headers}});
    if (response.status === 401 && !['login','signup'].includes(page)) {
        location.replace('/login.html');
        throw new Error('Session expired.');
    }
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Request failed.');
    return data;
}
async function withLoading(form, work) {
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    message('Please wait…');
    try { await work(); } catch (error) { message(error.message || 'Network error.'); }
    finally { button.disabled = false; }
}
function element(tag, text, className) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
}
function auth() {
    const form = byId('authForm');
    form.addEventListener('submit', event => {
        event.preventDefault();
        withLoading(form, async () => {
            const payload = {username:byId('username').value,password:byId('password').value};
            if (page === 'signup') payload.email = byId('email').value;
            await api('/' + page, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
            location.assign(page === 'signup' ? '/login.html' : '/index.html');
        });
    });
}
async function dashboard() {
    const [user, catalog] = await Promise.all([api('/session'), api('/catalog')]);
    byId('welcome').textContent = 'Welcome, ' + user.username;
    const select = byId('jobRole');
    for (const role of Object.keys(catalog.roles)) {
        const option = element('option', roleNames[role] || role);
        option.value = role;
        select.append(option);
    }
    for (const skill of catalog.skills) {
        const label = document.createElement('label');
        const input = document.createElement('input');
        input.type = 'checkbox'; input.value = skill;
        label.append(input, document.createTextNode(' ' + skill));
        byId('skills').append(label);
    }
    select.addEventListener('change', () => {
        const selected = catalog.roles[select.value] || [];
        for (const input of byId('skills').querySelectorAll('input')) input.checked = selected.includes(input.value);
    });
    const form = byId('analysisForm');
    form.querySelector('button').disabled = false;
    form.addEventListener('submit', event => {
        event.preventDefault();
        withLoading(form, async () => {
            const file = byId('resume').files[0];
            const skills = [...byId('skills').querySelectorAll('input:checked')].map(input => input.value);
            if (!file || !/\.(pdf|docx)$/i.test(file.name)) throw new Error('Select a PDF or DOCX file.');
            if (file.size >= 5 * 1024 * 1024) throw new Error('File must be below 5 MB.');
            if (!skills.length) throw new Error('Select at least one skill.');
            const payload = new FormData();
            payload.append('resume',file); payload.append('skills',skills.join(','));
            const result = await api('/analyze',{method:'POST',body:payload});
            location.assign('/result.html?id=' + encodeURIComponent(result.id));
        });
    });
}
async function history() {
    const rows = await api('/history');
    message(rows.length ? '' : 'No analyses yet.');
    for (const row of rows) {
        const tr = document.createElement('tr');
        const cell = document.createElement('td');
        const link = element('a',row.resume); link.href = '/result.html?id=' + encodeURIComponent(row.id);
        cell.append(link); tr.append(cell);
        for (const value of [row.matched_skills.join(', '),row.missing_skills.join(', '),row.score + '%',new Date(row.date).toLocaleString()]) tr.append(element('td',value));
        byId('historyTable').append(tr);
    }
}
async function resultPage() {
    const id = new URLSearchParams(location.search).get('id');
    if (!id || !/^\d+$/.test(id)) throw new Error('Select an analysis from History or upload a resume.');
    const data = await api('/results/' + id);
    byId('resumeName').textContent = data.resume;
    byId('scoreValue').textContent = data.score + '%';
    byId('scoreFill').style.width = data.score + '%';
    byId('skillChart').style.setProperty('--score',data.score + '%');
    const legend = `${data.matched_skills.length} matched / ${data.missing_skills.length} missing`;
    byId('skillChart').setAttribute('aria-label',legend);
    byId('chartLegend').textContent = legend;
    for (const [key, values, color] of [['matchedSkills',data.matched_skills,'green'],['missingSkills',data.missing_skills,'red']]) {
        if (!values.length) byId(key).append(element('span','None'));
        for (const skill of values) byId(key).append(element('span',skill,'tag ' + color));
    }
    for (const skill of data.missing_skills) byId('recommendations').append(element('li','Learn ' + skill));
    if (!data.missing_skills.length) byId('recommendations').append(element('li','All selected skills were detected.'));
    for (const [skill, evidence] of Object.entries(data.evidence)) byId('evidence').append(element('p',`${skill}: ${evidence.similarity.toFixed(4)} — ${evidence.keyword ? 'keyword: ' + evidence.keyword : 'no keyword evidence'}`));
    byId('print').addEventListener('click', () => window.print());
    byId('resultBody').hidden = false;
}
if (byId('logout')) byId('logout').addEventListener('click', async () => {
    try { await api('/logout',{method:'POST'}); location.replace('/login.html'); }
    catch (error) { message(error.message); }
});
(async () => {
    try {
        if (page === 'login' || page === 'signup') auth();
        else if (page === 'index') await dashboard();
        else if (page === 'history') await history();
        else if (page === 'result') await resultPage();
    } catch (error) { message(error.message || 'Network error.'); }
})();
