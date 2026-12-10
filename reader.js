'use strict';

const $ = (selector) => document.querySelector(selector);
const fileInput = $('#file');
const fileError = $('#file-error');
const library = $('#library');
const query = $('#query');
const sectionSelect = $('#section');
const results = $('#result-list');
const listStatus = $('#list-status');
const canvas = $('#page-canvas');
const modes = [...document.querySelectorAll('[data-mode]')];
let pdfjsPromise;
let fileSession;
let mode = 'contents';
let searchVersion = 0;

function scriptUrl(id) {
  const encoded = document.getElementById(id).textContent.trim();
  const bytes = Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0));
  return URL.createObjectURL(new Blob([bytes], {type:'text/javascript'}));
}

function loadEngine() {
  if (!pdfjsPromise) {
    const moduleUrl = scriptUrl('pdfjs-code');
    pdfjsPromise = import(moduleUrl).then((engine) => {
      engine.GlobalWorkerOptions.workerSrc = scriptUrl('pdfjs-worker');
      return engine;
    }).finally(() => URL.revokeObjectURL(moduleUrl)).catch((error) => {
      pdfjsPromise = undefined;
      throw error;
    });
  }
  return pdfjsPromise;
}

function normalized(value) {
  return value.normalize('NFKD').toLowerCase().replace(/\p{M}/gu, '').replace(/\s+/gu, ' ').trim();
}

function displayPage(session, page) {
  const printed = session.labels?.[page - 1];
  return printed && printed !== String(page) ? `Book p. ${printed}` : `PDF p. ${page}`;
}

async function collectOutline(document, items) {
  const refs = new Map();
  async function resolve(destination) {
    const value = typeof destination === 'string' ? await document.getDestination(destination) : destination;
    if (!Array.isArray(value)) return null;
    const ref = value[0];
    if (Number.isInteger(ref)) return ref + 1;
    if (ref?.num == null) return null;
    const key = `${ref.num}:${ref.gen}`;
    if (!refs.has(key)) refs.set(key, document.getPageIndex(ref).then((index) => index + 1).catch(() => null));
    return refs.get(key);
  }
  function collect(nodes, depth = 0) {
    return nodes.flatMap((item) => [{item, depth}, ...collect(item.items || [], depth + 1)]);
  }
  const entries = await Promise.all(collect(items).map(async ({item, depth}) => ({
    title:item.title.trim(), depth, page:await resolve(item.dest).catch(() => null),
  })));
  const partA = document.numPages === 484 && entries.some((item) => item.title === 'Drug listings and monographs' && item.page === 17) &&
    entries.some((item) => item.title.startsWith('Appendix I:') && item.page === 417);
  if (!partA) throw new Error('edition');

  // This copy has two broken named destinations in its opening pages.
  const front = new Map([['Cover', 1], ['Emergency doses for dogs and cats', 2]]);
  for (const [title, page] of front) {
    const entry = entries.find((item) => item.title === title);
    if (entry) entry.page = page;
    else entries.unshift({title, depth:0, page});
  }
  return entries.filter((entry) => entry.page >= 1 && entry.page <= document.numPages && entry.title)
    .map((entry) => {
      let group = 'guidance';
      if (entry.page >= 461) group = 'indexes';
      else if (entry.page >= 417) group = 'appendices';
      else if (entry.page >= 17) group = 'monographs';
      return {...entry, group};
    });
}

function closeSession(session) {
  if (!session) return;
  session.renderTask?.cancel();
  if (session.task) session.task.destroy().catch(() => {});
  if (session.url) URL.revokeObjectURL(session.url);
}

fileInput.addEventListener('change', async () => {
  const file = fileInput.files[0];
  if (!file) return;
  fileInput.value = '';
  closeSession(fileSession);
  const session = {page:1, renderVersion:0};
  fileSession = session;
  ++searchVersion;
  library.hidden = true;
  results.replaceChildren();
  fileError.hidden = true;
  $('#file-name').textContent = file.name;
  $('#file-status').textContent = 'Reading the PDF and its bookmarks…';
  $('#file-button').textContent = 'Change PDF';
  try {
    const [engine, data] = await Promise.all([loadEngine(), file.arrayBuffer()]);
    if (fileSession !== session) return;
    session.task = engine.getDocument({data, isEvalSupported:false, useWasm:false, useSystemFonts:true});
    const document = await session.task.promise;
    session.document = document;
    const [outline, labels] = await Promise.all([document.getOutline(), document.getPageLabels()]);
    session.outline = await collectOutline(document, outline || []);
    if (fileSession !== session) return;
    session.labels = labels;
    session.url = URL.createObjectURL(file);
    const monographs = session.outline.filter((entry) => entry.group === 'monographs' && entry.depth > 0);
    $('#file-status').textContent = `${document.numPages} PDF pages · ${monographs.length} drug monographs`;
    $('#page-number').max = document.numPages;
    sectionSelect.value = 'all';
    query.value = '';
    library.hidden = false;
    selectMode('contents');
    await showPage(4);
  } catch (error) {
    if (fileSession !== session) return;
    closeSession(session);
    fileSession = undefined;
    $('#file-status').textContent = 'Choose a PDF to continue.';
    fileError.textContent = error.message === 'edition'
      ? 'This file did not match the 484-page BSAVA 11th edition, Part A copy. Choose the canine and feline PDF.'
      : 'The PDF could not be opened. Check the file and try again.';
    fileError.hidden = false;
  }
});

function updateCurrentResult(page) {
  for (const button of results.querySelectorAll('button[data-page]')) {
    if (Number(button.dataset.page) === page) button.setAttribute('aria-current', 'location');
    else button.removeAttribute('aria-current');
  }
}

async function showPage(page, scroll = false) {
  const session = fileSession;
  if (!session?.document || page < 1 || page > session.document.numPages) return;
  const version = ++session.renderVersion;
  session.renderTask?.cancel();
  session.page = page;
  $('#previous').disabled = page <= 1;
  $('#next').disabled = page >= session.document.numPages;
  $('#page-number').value = page;
  $('#page-label').textContent = displayPage(session, page);
  $('#open-pdf').href = `${session.url}#page=${page}`;
  canvas.hidden = true;
  canvas.setAttribute('aria-label', `PDF page ${page}. Use Open in PDF reader for selectable text.`);
  $('#render-status').textContent = 'Rendering source page…';
  updateCurrentResult(page);
  if (scroll && matchMedia('(max-width:780px)').matches) $('#viewer').scrollIntoView({block:'start'});
  try {
    const pdfPage = await session.document.getPage(page);
    if (fileSession !== session || version !== session.renderVersion) return;
    const viewport = pdfPage.getViewport({scale:2});
    // A new canvas keeps overlapping render calls from sharing a drawing surface.
    const rendered = document.createElement('canvas');
    rendered.width = viewport.width;
    rendered.height = viewport.height;
    const job = pdfPage.render({canvas:rendered, viewport});
    session.renderTask = job;
    await job.promise;
    if (fileSession !== session || version !== session.renderVersion) return;
    canvas.width = rendered.width;
    canvas.height = rendered.height;
    canvas.getContext('2d').drawImage(rendered, 0, 0);
    canvas.hidden = false;
    $('#render-status').textContent = '';
  } catch {
    if (fileSession === session && version === session.renderVersion) {
      $('#render-status').textContent = 'Preview unavailable. Use Open in PDF reader to view this page.';
    }
  }
}

function showResults(items, totalText) {
  const session = fileSession;
  const fragment = document.createDocumentFragment();
  for (const item of items) {
    const li = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.page = item.page;
    const title = document.createElement('span');
    title.className = 'result-title';
    title.textContent = item.title;
    const locator = document.createElement('span');
    locator.className = 'result-page';
    locator.textContent = item.label || displayPage(session, item.page);
    button.append(title, locator);
    button.addEventListener('click', () => showPage(item.page, true));
    li.append(button);
    fragment.append(li);
  }
  results.replaceChildren(fragment);
  results.scrollTop = 0;
  updateCurrentResult(session.page);
  listStatus.textContent = totalText;
}

function updateContents() {
  const session = fileSession;
  if (!session?.outline || mode !== 'contents') return;
  const term = normalized(query.value);
  const group = sectionSelect.value;
  const matching = session.outline.filter((entry) =>
    (group === 'all' || group === entry.group) && normalized(entry.title).includes(term)
  );
  showResults(matching, matching.length ? `${matching.length} ${matching.length === 1 ? 'bookmark' : 'bookmarks'}` : 'No matching titles. Try Full text.');
}

function selectMode(nextMode) {
  ++searchVersion;
  mode = nextMode;
  for (const button of modes) button.setAttribute('aria-pressed', String(button.dataset.mode === mode));
  const isText = mode === 'text';
  $('#search-label').textContent = isText ? 'Search words or a phrase' : 'Drug or section title';
  query.placeholder = isText ? 'e.g. hyperkalaemia' : 'e.g. furosemide';
  $('#search-button').hidden = !isText;
  $('#filters').hidden = isText;
  if (isText) showResults([], 'Search the text of every PDF page.');
  else updateContents();
}

function pageTextIndex(session) {
  if (!session.indexPromise) {
    const pages = Array(session.document.numPages);
    session.indexPromise = (async () => {
      for (let start = 1; start <= pages.length; start += 8) {
        if (fileSession !== session) return null;
        await Promise.all(Array.from({length:Math.min(8, pages.length - start + 1)}, async (_, offset) => {
          const number = start + offset;
          const page = await session.document.getPage(number);
          const text = await page.getTextContent();
          pages[number - 1] = normalized(text.items.map((item) => item.str || '').join(' '));
        }));
        session.indexed = Math.min(start + 7, pages.length);
        if (fileSession === session && mode === 'text' && session.pendingSearch === searchVersion) {
          listStatus.textContent = `Indexing ${session.indexed} of ${pages.length} pages…`;
        }
      }
      return pages;
    })().catch((error) => {
      session.indexPromise = undefined;
      throw error;
    });
  }
  return session.indexPromise;
}

async function searchText() {
  const session = fileSession;
  if (!session?.document) return;
  const version = ++searchVersion;
  const term = normalized(query.value);
  if (!term) {
    showResults([], 'Enter a word or phrase to search.');
    return;
  }
  session.pendingSearch = version;
  showResults([], 'Searching the PDF…');
  try {
    const pages = await pageTextIndex(session);
    if (fileSession !== session || mode !== 'text' || version !== searchVersion || !pages) return;
    const matches = [];
    for (const [index, text] of pages.entries()) {
      if (text.includes(term)) {
        matches.push({page:index + 1, title:displayPage(session, index + 1), label:`PDF p. ${index + 1}`});
      }
    }
    showResults(matches, matches.length ? `${matches.length} matching ${matches.length === 1 ? 'page' : 'pages'}` : 'No matching pages. Try a shorter search or another spelling.');
  } catch {
    if (fileSession === session && version === searchVersion) showResults([], 'Text search was interrupted. Try again or browse by title.');
  }
}

for (const button of modes) button.addEventListener('click', () => selectMode(button.dataset.mode));
query.addEventListener('input', () => {
  if (mode === 'contents') updateContents();
  else {
    ++searchVersion;
    showResults([], 'Select Search to look for this phrase.');
  }
});
sectionSelect.addEventListener('change', updateContents);
$('#search-form').addEventListener('submit', (event) => {
  event.preventDefault();
  if (mode === 'text') searchText();
  else updateContents();
});
$('#page-form').addEventListener('submit', (event) => {
  event.preventDefault();
  showPage(Number($('#page-number').value));
});
$('#previous').addEventListener('click', () => showPage(fileSession.page - 1));
$('#next').addEventListener('click', () => showPage(fileSession.page + 1));
$('#zoom').addEventListener('change', (event) => {
  const surface = $('.page-surface');
  surface.classList.toggle('is-zoomed', event.target.value !== '100');
  surface.style.setProperty('--zoom', `${event.target.value}%`);
  surface.scrollLeft = 0;
});
// A separately downloaded HTML file can still reach the public emergency reference.
if (location.protocol === 'file:') {
  $('[data-emergency-link]').href = 'https://houman96.github.io/CS50-Python-Project-EDIA-v4/emergency.html';
}
