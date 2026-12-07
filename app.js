const form = document.querySelector('#entry-form');
const status = document.querySelector('#status');
const entries = document.querySelector('#entries');
const refresh = document.querySelector('#refresh');
let busy = false;

function message(text, error = false) {
  status.textContent = text;
  status.dataset.error = String(error);
}

async function request(options) {
  const response = await fetch('/api/entries', options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed.');
  return result;
}

function addText(parent, tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}

async function loadEntries() {
  refresh.disabled = true;
  try {
    const { entries: saved } = await request();
    entries.replaceChildren();
    if (!saved.length) addText(entries, 'p', 'No entries yet. Save your first details using the form.').className = 'empty';
    for (const entry of saved) {
      const article = document.createElement('article');
      article.className = 'entry';
      addText(article, 'h3', entry.name);
      if (entry.email) addText(article, 'p', entry.email);
      if (entry.note) addText(article, 'p', entry.note);
      const date = addText(article, 'time', new Date(entry.created_at).toLocaleString());
      date.dateTime = entry.created_at;
      if (entry.filename) {
        const link = addText(article, 'a', `Download PDF: ${entry.filename}`);
        link.href = `/api/files/${encodeURIComponent(entry.id)}`;
        link.download = entry.filename;
      }
      entries.append(article);
    }
    return true;
  } catch {
    entries.replaceChildren();
    addText(entries, 'p', 'Cannot load entries. Run python3 server.py and open http://localhost:8080.').className = 'empty';
    return false;
  } finally {
    refresh.disabled = false;
  }
}

function fileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = () => reject(new Error('Could not read the PDF. Please choose it again.'));
    reader.readAsDataURL(file);
  });
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (busy) return;
  const name = form.elements.namedItem('name');
  name.setCustomValidity(name.value.trim() ? '' : 'Please enter your name.');
  if (!form.reportValidity()) return;
  const file = form.elements.namedItem('pdf').files[0];
  if (file && (!file.name.toLowerCase().endsWith('.pdf') || file.size > 5 * 1024 * 1024)) {
    message('Please choose a PDF file no larger than 5 MB.', true);
    return;
  }
  const payload = Object.fromEntries(['name', 'email', 'note'].map(key => [key, form.elements.namedItem(key).value.trim()]));
  busy = true;
  for (const control of form.elements) control.disabled = true;
  message('Saving…');
  try {
    if (file) {
      payload.filename = file.name;
      payload.pdf = await fileAsBase64(file);
    }
    await request({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    form.reset();
    const loaded = await loadEntries();
    message(loaded ? 'Saved! Your details and PDF are stored on this computer.' : 'Saved successfully. Click Refresh to try loading the entries again.');
  } catch (error) {
    message(`Could not save: ${error.message} Check that the local server is running.`, true);
  } finally {
    busy = false;
    for (const control of form.elements) control.disabled = false;
  }
});
form.elements.namedItem('name').addEventListener('input', event => event.target.setCustomValidity(''));
refresh.addEventListener('click', loadEntries);
loadEntries();
