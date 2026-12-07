// Find the details form once; its fields and submit handler are used below.
const form = document.querySelector('#entry-form');
// Find the live status message that announces save progress and errors.
const status = document.querySelector('#status');
// Find the container where saved entry cards will be inserted.
const entries = document.querySelector('#entries');
// Find the Refresh button that reloads entries from this app instance.
const refresh = document.querySelector('#refresh');
// Track an in-progress save to avoid submitting the same form twice.
let busy = false;

// Show one status message and mark whether CSS should style it as an error.
function message(text, error = false) {
  // Insert plain text, so status messages are never interpreted as HTML.
  status.textContent = text;
  // Set data-error to "true" or "false" for the red/green CSS rules.
  status.dataset.error = String(error);
}

// Send a request to the details API and convert HTTP failures into JavaScript errors.
async function request(options) {
  // Build a relative API URL so both / and /dev/ work behind Istio path rewriting.
  const response = await fetch(new URL('api/entries', document.baseURI), options);
  // Read the server JSON containing entries, save proof or an error message.
  const result = await response.json();
  // Reject non-2xx HTTP responses so callers display an error rather than false success.
  if (!response.ok) throw new Error(result.error || 'Request failed.');
  // Give the caller the parsed JSON response.
  return result;
}

// Create a DOM element containing plain text and attach it to the requested parent.
function addText(parent, tag, text) {
  // Create the requested HTML element, such as p, h3, time or a.
  const element = document.createElement(tag);
  // Use textContent to prevent saved names/notes from becoming executable HTML.
  element.textContent = text;
  // Attach the new element as the parent's last child.
  parent.append(element);
  // Return the element so the caller can add classes or link attributes.
  return element;
}

// Fetch saved details and rebuild the visible list of entry cards.
async function loadEntries() {
  // Prevent overlapping refresh clicks while an entries request is running.
  refresh.disabled = true;
  // Attempt the asynchronous operation; catch handles failures and finally restores controls.
  try {
    // Read the response entries field into a local variable called saved.
    const { entries: saved } = await request();
    // Clear the old list before inserting fresh entries or an error message.
    entries.replaceChildren();
    // Show a helpful empty state when this instance has no saved records.
    if (!saved.length) addText(entries, 'p', 'No entries yet. Save your first details using the form.').className = 'empty';
    // Create one visible card for each saved details record.
    for (const entry of saved) {
      // Use an article element to group one person's saved details and attachment link.
      const article = document.createElement('article');
      // Apply the entry card styling from styles.css.
      article.className = 'entry';
      // Display the saved name as plain text in the card heading.
      addText(article, 'h3', entry.name);
      // Display the optional email only when a value was saved.
      if (entry.email) addText(article, 'p', entry.email);
      // Display the optional note only when a value was saved.
      if (entry.note) addText(article, 'p', entry.note);
      // Convert the UTC server timestamp into the visitor's local date and time.
      const date = addText(article, 'time', new Date(entry.created_at).toLocaleString());
      // Preserve the original machine-readable timestamp on the time element.
      date.dateTime = entry.created_at;
      // Only add a PDF download link when this record has an attachment.
      if (entry.filename) {
        // Show the uploaded filename as plain text in the PDF link.
        const link = addText(article, 'a', `Download PDF: ${entry.filename}`);
        // Encode the generated ID and build the environment-relative PDF download URL.
        link.href = new URL(`api/files/${encodeURIComponent(entry.id)}`, document.baseURI).href;
        // Suggest the original filename when the browser downloads the attachment.
        link.download = entry.filename;
      }
      // Add the completed entry card to the saved entries container.
      entries.append(article);
    }
    // Report that the refreshed list loaded successfully.
    return true;
  // Handle network or server failure without leaving old entries displayed as current data.
  } catch {
    // Clear the old list before inserting fresh entries or an error message.
    entries.replaceChildren();
    // Display a retry instruction when the entries request fails.
    addText(entries, 'p', 'Cannot load entries. Please try Refresh in a moment.').className = 'empty';
    // Tell the save handler that the save may have succeeded even though refreshing failed.
    return false;
  // Run cleanup whether the operation succeeded or threw an error.
  } finally {
    // Restore the Refresh button after the list request finishes.
    refresh.disabled = false;
  }
}

// Convert the chosen PDF to Base64 so binary bytes can travel inside form JSON.
function fileAsBase64(file) {
  // Expose FileReader's callback result as an awaitable Promise.
  return new Promise((resolve, reject) => {
    // Create the browser API that reads a file the visitor explicitly selected.
    const reader = new FileReader();
    // Remove the data-URL prefix and resolve with just the Base64 content.
    reader.onload = () => resolve(reader.result.split(',')[1]);
    // Reject the Promise if the browser cannot read the selected file.
    reader.onerror = () => reject(new Error('Could not read the PDF. Please choose it again.'));
    // Read the file asynchronously; this is encoding, not encryption or a server upload.
    reader.readAsDataURL(file);
  });
}

// Handle the form in JavaScript so saving does not reload the entire page.
form.addEventListener('submit', async event => {
  // Stop the browser's normal form navigation.
  event.preventDefault();
  // Ignore a second submit while the first save is still running.
  if (busy) return;
  // Get the name input to validate whitespace-only names.
  const name = form.elements.namedItem('name');
  // Require a name containing actual text, not just spaces.
  name.setCustomValidity(name.value.trim() ? '' : 'Please enter your name.');
  // Let the browser display required/email/length errors before sending any request.
  if (!form.reportValidity()) return;
  // Read the first selected PDF; the attachment is optional.
  const file = form.elements.namedItem('pdf').files[0];
  // Check the file extension and 5 MiB limit in the browser; the server validates again.
  if (file && (!file.name.toLowerCase().endsWith('.pdf') || file.size > 5 * 1024 * 1024)) {
    // Show the validation error without trying to read or upload the file.
    message('Please choose a PDF file no larger than 5 MB.', true);
    // Leave this handler after validation fails.
    return;
  }
  // Collect trimmed name, email and note values into the JSON request object.
  const payload = Object.fromEntries(['name', 'email', 'note'].map(key => [key, form.elements.namedItem(key).value.trim()]));
  // Mark saving as active before awaiting any file or network operations.
  busy = true;
  // Disable every form control during saving to prevent duplicate submissions and edits.
  for (const control of form.elements) control.disabled = true;
  // Tell the visitor that the request is in progress.
  message('Saving…');
  // Attempt the asynchronous operation; catch handles failures and finally restores controls.
  try {
    // Only include attachment data when a file was selected.
    if (file) {
      // Send the original filename for server validation and later display.
      payload.filename = file.name;
      // Wait for Base64 encoding and attach the result to the form JSON.
      payload.pdf = await fileAsBase64(file);
    }
    // POST JSON to the server; its storage field reports where the PDF was saved.
    const saved = await request({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    // Clear the form after the server confirms the save.
    form.reset();
    // Refresh the saved entries list after a successful save.
    const loaded = await loadEntries();
    // Distinguish durable S3 PDF storage from temporary per-pod details in the success message.
    const savedMessage = saved.storage === 's3' ? 'Saved! Your PDF is in S3. Details are temporary on this app instance.' : 'Saved! Details are temporary on this app instance.';
    // Report a successful save even if the subsequent entries refresh needs a retry.
    message(loaded ? savedMessage : 'Saved successfully. Click Refresh to load the entries again.');
  // Catch encoding, network and API failures from this save attempt.
  } catch (error) {
    // Display the failure as text and mark it for error styling.
    message(`Could not save: ${error.message}`, true);
  // Run cleanup whether the operation succeeded or threw an error.
  } finally {
    // Allow another save after this attempt has completed.
    busy = false;
    // Re-enable all form controls on both success and failure.
    for (const control of form.elements) control.disabled = false;
  }
});
// Clear an old custom name-validation error when the visitor edits that field.
form.elements.namedItem('name').addEventListener('input', event => event.target.setCustomValidity(''));
// Reload the saved entries when the visitor clicks Refresh.
refresh.addEventListener('click', loadEntries);
// Load existing entries as soon as the deferred script runs.
loadEntries();

// Fetch environment/slot/version for the badge; a failed badge request must not break the form.
fetch(new URL('api/info', document.baseURI)).then(response => response.json()).then(info => {
  // Show DEV/PROD, the rollout colour, and a short image-version identifier.
  document.querySelector('.local-label').textContent = `${info.environment.toUpperCase()} · ${info.slot} · ${info.version.slice(0, 7)}`;
// Ignore this nonessential display request's failure; the main form remains usable.
}).catch(() => {});

// Read the active storage mode so the footer describes the deployed behavior correctly.
fetch(new URL('api/storage', document.baseURI)).then(response => response.json()).then(storage => {
  // Select the storage explanation based on the server's reported mode.
  document.querySelector('.storage-note').textContent = storage.mode === 's3'
    // Explain that S3 PDFs are durable while details remain temporary on each application version.
    ? 'PDFs are saved privately in S3. Details are temporary per version. Use test data only.'
    // Describe temporary local-mode storage when S3 is not configured.
    : 'Learning demo: details and PDFs are temporary on this instance. Use test data only.';
// Ignore this nonessential display request's failure; the main form remains usable.
}).catch(() => {});
